"""Firebase ID token validation and user-scoped Firestore access. No admin keys."""
import re
import threading
import time
from datetime import UTC, datetime
from uuid import uuid4

import jwt
import requests
from cryptography import x509
from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request

PROJECT = "veriguard-ps09"
# A freshly issued token may predate the local clock's next tick.
ISSUANCE_SKEW_SECONDS = 5
ISSUER = f"https://securetoken.google.com/{PROJECT}"
CERTS = "https://www.googleapis.com/robot/v1/metadata/x509/securetoken@system.gserviceaccount.com"
BASE = f"https://firestore.googleapis.com/v1/projects/{PROJECT}/databases/(default)/documents"
router = APIRouter(prefix="/api")
_keys = {}
_expires = 0.0
_key_lock = threading.Lock()


def unauthorized():
    return HTTPException(401, "A valid Firebase sign-in is required.",
                         headers={"WWW-Authenticate": "Bearer"})


def signing_key(kid):
    global _keys, _expires
    with _key_lock:
        if time.monotonic() >= _expires:
            try:
                response = requests.get(CERTS, timeout=(4, 8), allow_redirects=False)
                response.raise_for_status()
                keys = {k: x509.load_pem_x509_certificate(v.encode()).public_key()
                        for k, v in response.json().items()}
                ttl = re.search(r"max-age=(\d+)", response.headers.get("Cache-Control", ""))
                lifetime = int(ttl[1]) if ttl else 60
                _expires = time.monotonic() + max(0, lifetime - int(response.headers.get("Age", 0)))
                _keys = keys
            except (requests.RequestException, ValueError, AttributeError, TypeError):
                raise HTTPException(503, "Sign-in verification unavailable.") from None
        if kid not in _keys:
            raise unauthorized()
        return _keys[kid]


def identity(request: Request):
    scheme, _, token = request.headers.get("authorization", "").partition(" ")
    if scheme.lower() != "bearer" or not token or len(token) > 8192:
        raise unauthorized()
    try:
        header = jwt.get_unverified_header(token)
        kid = header.get("kid")
        if header.get("alg") != "RS256" or not isinstance(kid, str) or not kid:
            raise unauthorized()
        claims = jwt.decode(token, signing_key(kid), algorithms=["RS256"],
                            audience=PROJECT, issuer=ISSUER,
                            leeway=ISSUANCE_SKEW_SECONDS,
                            options={"require": ["exp", "iat", "auth_time", "sub", "iss", "aud"],
                                     "strict_aud": True})
        uid = claims["sub"]
        now = time.time()
        if (not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", uid)
                or type(claims["exp"]) is not int or claims["exp"] <= now
                or type(claims["iat"]) is not int
                or type(claims["auth_time"]) is not int
                or not 0 < claims["auth_time"] <= now + ISSUANCE_SKEW_SECONDS):
            raise unauthorized()
    except (jwt.InvalidTokenError, ValueError, TypeError, OverflowError):
        raise unauthorized() from None
    return uid, token


def firestore(user, method, suffix="", **kwargs):
    uid, token = user
    url = f"{BASE}/users/{uid}/analyses{suffix}"
    try:
        r = requests.request(method, url, headers={"Authorization": f"Bearer {token}"},
                             timeout=(4, 12), allow_redirects=False, **kwargs)
        if r.status_code == 401:
            raise unauthorized()
        if r.status_code == 403:
            raise HTTPException(403, "History access denied.")
        if r.status_code == 404:
            raise HTTPException(404, "Saved analysis not found.")
        if r.status_code == 400:
            raise HTTPException(400, "Invalid history request.")
        if r.status_code // 100 != 2:
            raise HTTPException(503, "History unavailable.")
        return r.json() if r.content else {}
    except (requests.RequestException, ValueError):
        raise HTTPException(503, "History unavailable.") from None


def encode_result(row):
    fields = {k: {"stringValue": row[k]} for k in ("model", "status")}
    for k in ("score", "threshold"):
        fields[k] = {"nullValue": None} if row[k] is None else {"doubleValue": row[k]}
    return {"mapValue": {"fields": fields}}


def save_summary(user, kind, results):
    fields = {
        "kind": {"stringValue": kind},
        "createdAt": {"timestampValue": datetime.now(UTC).isoformat()},
        "results": {"arrayValue": {"values": [encode_result(row) for row in results]}},
    }
    doc_id = uuid4().hex
    firestore(user, "POST", params={"documentId": doc_id}, json={"fields": fields})
    return doc_id


def summary(doc):
    fields = doc["fields"]
    rows = []
    for value in fields["results"]["arrayValue"]["values"]:
        row = value["mapValue"]["fields"]
        data = {k: row[k]["stringValue"] for k in ("model", "status")}
        for k in ("score", "threshold"):
            data[k] = None if "nullValue" in row[k] else float(
                row[k].get("doubleValue", row[k].get("integerValue")))
        rows.append(data)
    return {"id": doc["name"].rsplit("/", 1)[1], "kind": fields["kind"]["stringValue"],
            "createdAt": doc["createTime"], "results": rows}


@router.get("/me")
def me(user=Depends(identity)):
    return {"uid": user[0]}


@router.get("/history")
def history(limit: int = Query(20, ge=1, le=50),
            cursor: str | None = Query(None, max_length=2048), user=Depends(identity)):
    params = {"pageSize": limit, "orderBy": "createdAt desc"}
    if cursor:
        params["pageToken"] = cursor
    page = firestore(user, "GET", params=params)
    return {"items": [summary(doc) for doc in page.get("documents", [])],
            "nextCursor": page.get("nextPageToken")}


@router.get("/history/{doc_id}")
def detail(doc_id: str = Path(pattern="^[0-9a-f]{32}$"), user=Depends(identity)):
    return summary(firestore(user, "GET", "/" + doc_id))


@router.delete("/history/{doc_id}", status_code=204)
def remove(doc_id: str = Path(pattern="^[0-9a-f]{32}$"), user=Depends(identity)):
    firestore(user, "DELETE", "/" + doc_id)
