"""Explicit live test. Uses two disposable accounts and synthetic fixtures only."""
import io
import json
import secrets
import sys
from contextlib import ExitStack
from pathlib import Path
from uuid import uuid4

import requests
from PIL import Image

from firebase_backend import BASE, PROJECT, encode_result

ROOT = "http://127.0.0.1:8787/api"
AUTH = "https://identitytoolkit.googleapis.com/v1/accounts:"


def auth(action, payload):
    response = requests.post(AUTH + action, params={"key": config["apiKey"]},
                             json=payload, timeout=20)
    if response.status_code != 200:
        raise RuntimeError(action, response.status_code,
                           response.json().get("error", {}).get("message", "").split(" : ")[0])
    return response.json()


def account(stack):
    login = {"email": f"vgtest-{uuid4().hex}@example.invalid",
             "password": secrets.token_urlsafe(24) + "Aa7!", "returnSecureToken": True}
    created = auth("signUp", login)
    stack.callback(auth, "delete", {"idToken": created["idToken"]})
    signed = auth("signInWithPassword", login)
    assert signed["localId"] == created["localId"]
    return signed["localId"], {"Authorization": "Bearer " + signed["idToken"]}


def send(method, url, headers, expected=200, **kwargs):
    r = requests.request(method, url, headers=headers, timeout=60, **kwargs)
    assert r.status_code == expected, (method, r.status_code, expected)
    return r.json() if r.content else {}


def run(stack):
    uid, a = account(stack)
    _, b = account(stack)
    assert send("GET", ROOT + "/me", a) == {"uid": uid}
    print("PASS sign-up, password login and Firebase ID verification")
    history = ROOT + "/history"
    db = f"{BASE}/users/{uid}/analyses"
    for side in (32, 120):
        buf = io.BytesIO()
        Image.new("RGB", (side, side), "gray").save(buf, "PNG")
        scan = send("POST", ROOT + "/analyze?save=true", a,
                    files={"file": ("private.png", buf.getvalue())})
        assert scan["history"]["saved"] is True, scan["history"]
        record = scan["history"]["id"]
        stack.callback(send, "DELETE", db + "/" + record, a)
        item = send("GET", history + "/" + record, a)
        assert item["kind"] == "image" and item["results"][0]["model"] == scan["results"][0]["model"]
    page = send("GET", history + "?limit=1", a)
    assert len(page["items"]) == 1 and page["nextCursor"]
    second = send("GET", history, a, params={"limit": 1, "cursor": page["nextCursor"]})
    assert second["items"][0]["id"] != page["items"][0]["id"]
    assert not send("GET", history, b)["items"]
    print("PASS real inference, opt-in save, single read, pagination and separate histories")
    url = db + "/" + record
    fields = send("GET", url, a)["fields"]
    assert set(fields) == {"kind", "createdAt", "results"}
    assert set(fields["results"]["arrayValue"]["values"][0]["mapValue"]["fields"]) == {
        "status", "model", "threshold", "score"}
    send("GET", url, {}, 403)
    send("GET", url, b, 403)
    send("GET", db, b, 403)
    send("DELETE", url, b, 403)
    send("PATCH", url, a, 403, json={"fields": fields})
    send("POST", db, b, 403, params={"documentId": uuid4().hex}, json={"fields": fields})
    send("POST", db, a, 403, params={"documentId": uuid4().hex},
         json={"fields": {**fields, "filename": {"stringValue": "private.png"}}})
    print("PASS unauthenticated and cross-user requests blocked, overwrites and extra fields rejected")
    fields["kind"] = {"stringValue": "video"}
    fields["results"]["arrayValue"]["values"] = [
        encode_result(dict(model=m, status="Inconclusive", score=None, threshold=None))
        for m in ("video", "texture", "speech")]
    extra = uuid4().hex
    send("POST", db, a, params={"documentId": extra}, json={"fields": fields})
    stack.callback(send, "DELETE", db + "/" + extra, a)
    assert len(send("GET", history + "/" + extra, a)["results"]) == 3
    for doc in send("GET", history, a)["items"]:
        send("DELETE", history + "/" + doc["id"], a, 204)
    assert not send("GET", history, a)["items"]
    print("PASS multi-model summary and deletion, history verified empty")


if __name__ == "__main__":
    if sys.argv[1:] != ["--live"] or not __debug__:
        sys.exit("Use python smoke_firebase.py --live to test the live project.")
    config = json.loads(Path(__file__).with_name("firebase.web.local.json").read_text())
    assert config["projectId"] == PROJECT
    with ExitStack() as cleanup:
        run(cleanup)
    print("PASS disposable accounts removed")
