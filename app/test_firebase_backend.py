"""Offline tests. No Firebase project access and no real accounts or uploads."""
import time
import subprocess
from pathlib import Path
from datetime import datetime,UTC
import unittest
from unittest.mock import patch

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import HTTPException
from fastapi.testclient import TestClient

import firebase_backend as fb
from server import app


class FirebaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app, base_url="http://127.0.0.1:8787")
        cls.private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        cls.files = {"file": ("private.jpg", b"example")}

    def bearer(self, **override):
        now = int(time.time())
        claims = dict(iss=fb.ISSUER, aud=fb.PROJECT, sub="demo", exp=now+3600, iat=now, auth_time=now)
        token = jwt.encode({**claims, **override}, self.private, algorithm="RS256", headers={"kid": "demo"})
        return {"Authorization": "Bearer " + token}

    def test_signed_claims(self):
        with patch.object(fb, "signing_key", return_value=self.private.public_key()):
            self.assertEqual(self.client.get("/api/me", headers=self.bearer()).json(), {"uid": "demo"})
            for key, val in [("sub", "../other"), ("sub", ""), ("iss", "elsewhere"),
                             ("aud", "wrong-project"), ("exp", 1), ("auth_time", 9999999999)]:
                with self.subTest(key=key, val=val):
                    response = self.client.get("/api/me", headers=self.bearer(**{key: val}))
                    self.assertEqual(response.status_code, 401)

    def test_invalid_signature(self):
        other_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        with patch.object(fb, "signing_key", return_value=other_key.public_key()):
            self.assertEqual(self.client.get("/api/history", headers=self.bearer()).status_code, 401)

    def test_issuance_clock_skew_does_not_extend_expiration(self):
        now = int(time.time())
        with patch.object(fb, "signing_key", return_value=self.private.public_key()):
            for claims, expected in [
                (dict(iat=now+2,auth_time=now+2),200),
                (dict(iat=now+30,auth_time=now+30),401),
                (dict(iat=now-3601,auth_time=now-3601,exp=now-1),401),
            ]:
                self.assertEqual(self.client.get("/api/me",headers=self.bearer(**claims)).status_code,expected)

    def test_no_auth_no_history(self):
        with patch("engine.analyze") as analyze, patch.object(fb, "firestore") as db:
            self.assertEqual(self.client.post("/api/analyze?save=true", files=self.files).status_code, 401)
            self.assertEqual(self.client.get("/api/history").status_code, 401)
            self.assertEqual(self.client.delete("/api/history/" + "a"*32).status_code, 401)
            self.assertEqual(self.client.get("/api/me", headers={"Authorization":"Bearer broken"}).status_code, 401)
            analyze.assert_not_called()
            db.assert_not_called()

    def test_local_analysis_stays_offline(self):
        with patch("engine.analyze", return_value={"results": []}), \
             patch.object(fb, "identity") as auth, patch.object(fb, "firestore") as db:
            r = self.client.post("/api/analyze", files=self.files, headers=self.bearer())
            result=r.json()
            self.assertEqual(datetime.fromisoformat(result.pop("analysedAt")).tzinfo,UTC)
            self.assertEqual(result, {"results": []})
            auth.assert_not_called()
            db.assert_not_called()

    def test_storage_outage_preserves_report(self):
        with patch("engine.analyze", return_value={"results": [], "sha256": "local"}), \
             patch.object(fb, "signing_key", return_value=self.private.public_key()), \
             patch.object(fb, "firestore", side_effect=HTTPException(503, "unavailable")):
            r = self.client.post("/api/analyze?save=true", files=self.files, headers=self.bearer())
            self.assertEqual(r.status_code, 200)
            self.assertEqual(r.json()["sha256"], "local")
            self.assertIsNone(r.json()["history"]["saved"])

    def test_reject_cross_origin_mutations(self):
        headers = {"Origin": "https://example.invalid"}
        self.assertEqual(self.client.delete("/api/history/" + "b"*32, headers=headers).status_code, 403)
        self.assertEqual(self.client.post("/api/analyze", files=self.files, headers=headers).status_code, 403)

    def test_hash_mismatch_prevents_save(self):
        with patch("engine.analyze",return_value={"results": [], "sha256":"a"*64}), \
             patch.object(fb,"signing_key",return_value=self.private.public_key()), \
             patch.object(fb,"save_summary") as save:
            headers={**self.bearer(),"X-Content-SHA256":"b"*64}
            r=self.client.post("/api/analyze?save=true",files=self.files,headers=headers)
            self.assertEqual(r.status_code,422)
            save.assert_not_called()

    def test_video_frames_only_on_request_and_local(self):
        def analyze(path,previews=None):
            if previews is not None:
                previews.append("demo")
            return {"results": [],"sha256":"c"*64}
        with patch("engine.analyze",side_effect=analyze), \
             patch.object(fb,"signing_key",return_value=self.private.public_key()), \
             patch.object(fb,"save_summary",return_value="abc") as save:
            files={"file":("demo.mp4",b"test")}
            self.assertNotIn("framePreviews",self.client.post("/api/analyze",files=files).json())
            r=self.client.post("/api/analyze?save=true&frames=true",files=files,headers=self.bearer())
            self.assertEqual(r.json()["framePreviews"],["demo"])
            self.assertEqual(save.call_args.args[1:],("video",[]))

    def test_language_cannot_change_detector_result(self):
        rows=[dict(model='speech',status='Below cutoff',score=0.2,threshold=0.5)]
        with patch("engine.analyze",side_effect=lambda *a,**k:dict(results=rows)), \
             patch("spoken_language.identify",side_effect=[dict(status='estimated',code='hi'),RuntimeError()]):
            for expected in ('estimated','unavailable'):
                with self.assertLogs(level='WARNING') if expected=='unavailable' else self.subTest(expected):
                    data=self.client.post('/api/analyze',files={'file':('a.wav',b'fixture')}).json()
                self.assertEqual(data['results'],rows)
                self.assertEqual(data['language']['status'],expected)

    def test_timeout_preserves_video(self):
        import engine
        with patch("engine.video",return_value=([{"model":"video"}],[1.5])), \
             patch("engine.audio_track",side_effect=subprocess.TimeoutExpired("ffmpeg",35)), \
             patch("pathlib.Path.open",unittest.mock.mock_open(read_data=b"video")):
            with patch("hashlib.file_digest") as digest:
                digest.return_value.hexdigest.return_value="abc"
                r=engine.analyze(Path("clip.mp4"))
        self.assertEqual(r["results"][0]["model"],"video")
        self.assertEqual(r["results"][1]["status"],"Inconclusive")
        self.assertEqual(r["sampled_seconds"],[1.5])


if __name__ == "__main__":
    unittest.main()
