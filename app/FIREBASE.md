# VerifAI | Firebase backend

## Environment

[Firebase project](https://console.firebase.google.com/project/veriguard-ps09/overview) · [Authentication](https://console.firebase.google.com/project/veriguard-ps09/authentication/providers) · [Published rules](https://console.firebase.google.com/project/veriguard-ps09/firestore/databases/-default-/security/rules)

| Component | Configuration |
| --- | --- |
| Project | `veriguard-ps09` on Spark, no billing upgrade |
| Web registration | VeriGuard Web, app ID `1:82387619947:web:269af3a89dcbcc208aa12e` |
| Login | Firebase Authentication with email and password |
| Saved history | Cloud Firestore Standard, database `(default)`, Mumbai `asia-south1` |
| Inference | Local FastAPI at `http://127.0.0.1:8787` |
| Excluded | Analytics, Gemini, Hosting, Storage uploads, scheduled backups and public inference |

The VerifAI interface includes registration, sign-in, password reset requests and sign-out. Guest scans can run offline after setup. Authentication and saved history need network access. All media processing runs on the local server.

## Implemented integration

1. Use the Firebase Web SDK with the settings from `firebase.web.local.json` in this directory. This local file is ignored by Git. Another developer can copy the public config from Firebase Project settings → General → Your apps → VeriGuard Web. See [Firebase web keys](https://firebase.google.com/docs/projects/api-keys). Never bundle admin credentials.
2. Register with `createUserWithEmailAndPassword` or sign in with `signInWithEmailAndPassword`. Obtain a Firebase ID token using `await user.getIdToken()`. The browser talks directly to Firebase for credentials. Keep passwords and tokens out of URLs, logs, exported reports and analytics.
3. Send `Authorization: Bearer <Firebase ID token>` for protected requests. The API derives the user ID from the verified token. The local client and API share one origin. The browser connection policy additionally allows Firebase Identity Toolkit and Secure Token. `GET /api/client-config` exposes only four public web settings. The local Firebase SDK uses browser session persistence.
4. Leave saving off by default. Ask the user before enabling it. Use multipart field `file` and let the browser set the multipart boundary. If history saving fails, keep the completed local report available.
5. On logout call Firebase `signOut`, clear the displayed history and remove any local preview. The backend uses no session cookies.

## API

| Route | Requires ID token | Response |
| --- | --- | --- |
| `GET /api/status` | No | Available inference models and device |
| `GET /api/client-config` | No | Public web app settings |
| `POST /api/analyze` | No | Local report only, even with an Authorization header |
| `POST /api/analyze?save=true` | Yes | Local report plus `history` save outcome |
| `POST /api/analyze?frames=true` | No | For video only, adds local JPEG previews for each usable timestamp. Can be combined with authenticated saving. |
| `GET /api/me` | Yes | Verified `uid` |
| `GET /api/history?limit=20` | Yes | Newest first, `items` and `nextCursor`. Limit 1–50. Pass the URL-encoded cursor as `cursor` for the next page |
| `GET /api/history/{id}` | Yes | One saved summary |
| `DELETE /api/history/{id}` | Yes | HTTP 204, no response body |

A successful save adds `{"history":{"saved":true,"id":"<32 lowercase hex characters>"}}`. A rejected write returns `saved: false` with `detail`. A service failure can leave the write unconfirmed and returns `saved: null`. Refresh history before attempting to save again. With an invalid token the server rejects a save request before inference. A 401 may require token refresh or a new sign-in. A 403 indicates a denied request. A 503 indicates service unavailability.

Example saved item with illustrative values

```json
{
  "id": "0123456789abcdef0123456789abcdef",
  "kind": "image",
  "createdAt": "2026-12-18T16:40:00Z",
  "results": [
    {"model": "portraits", "status": "Inconclusive", "score": null, "threshold": null}
  ]
}
```

Display **Below cutoff** as “This model did not flag the sample.” A score cannot establish authenticity. Preserve inconclusive results and separate visual and audio results.

## Security and retention

- [firebase_backend.py](firebase_backend.py) verifies RS256 signatures against cached Google certificates and checks project, issuer, expiration, issue time, authentication time and user ID. It does not check immediate token revocation. See [Firebase ID token verification](https://firebase.google.com/docs/auth/admin/verify-id-tokens).
- Firestore receives the user's token via the [Firestore REST API](https://firebase.google.com/docs/firestore/use-rest-api). No service account or admin private key is required. The published [firestore.rules](firestore.rules) enforce owner-only access at `users/{uid}/analyses/{id}`. Local rule file changes require a separate publish.
- The only saved fields are media kind, creation timestamp and up to three model results. No raw data, filename, hash, EXIF, detailed explanations, preview or frame timestamps are saved. Firebase Authentication separately manages login details. Summaries remain until deleted. Delete saved records before deleting a user account.
- An owner can submit a schema-valid record directly through Firestore. Treat history as a personal convenience. Official or tamper-evident reports require trusted server-only writes or signing.
- Before public release, decide the hosting origin, HTTPS, abuse limits, retention, account deletion and token revocation policy. The current server accepts only loopback hosts. This setup does not deploy model inference online.

## Verification

Start `Start-VerifAI.cmd` if the server is stopped. Run from PowerShell in the application folder.

```powershell
.\.venv\Scripts\python.exe -m unittest -v test_firebase_backend
.\.venv\Scripts\python.exe smoke_firebase.py --live
```

The unit suite runs offline. The explicit live test uses the [Firebase Auth REST API](https://firebase.google.com/docs/reference/rest/auth) to create two disposable accounts, runs generated images through the server, checks pagination and isolation, rejects unsafe writes, tests a three-result fixture and removes the records and accounts. It consumes a small number of Firebase operations. No email messages are sent.

The verifier allows five seconds of issuance clock skew for newly signed tokens. Expiration is checked without an extension. See [Firebase token clock skew](https://firebase.google.com/docs/reference/admin/python/firebase_admin.auth#firebase_admin.auth.verify_id_token).
