"""Offline smoke check of deployment files and model integrity."""
import hashlib
import io
from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image
import engine
from server import app

if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    for name, digest in [
        ("models/speech/encoder/model.safetensors", "132ac7f4ad2de4d6652f6f6b25354d0f4f22dbd7a8e94d9e03dd4e2518591ca9"),
        ("language/whisper-tiny/model.safetensors", "7ebd0e69e78190ffe1438491fa05cc1f5c1aa3a4c4db3bc1723adbb551ea2395"),
    ]:
        with (root / name).open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != digest:
                raise RuntimeError(f"Check Git LFS download for {name}")
    for model in engine.FILES:
        engine.cutoff(model)
    with TestClient(app, base_url="http://127.0.0.1:8787") as client:
        assert client.get("/").is_success
        assert all(client.get("/api/status").json()["models"].values())
        buf = io.BytesIO()
        Image.new("RGB", (32, 32), "gray").save(buf, "PNG")
        response = client.post("/api/analyze", files={"file": ("check.png", buf.getvalue())})
        assert response.is_success and response.json()["results"][0]["model"] == "cifake"
    print("Verified model integrity, application shell, status and image inference.")