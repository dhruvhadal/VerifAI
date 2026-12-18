"""Windows double-click entry point. Bind only to this device."""
import json
from threading import Thread
from time import sleep
from urllib.request import urlopen
import webbrowser

URL = "http://127.0.0.1:8787/"


def running():
    try:
        with urlopen(URL + "api/status", timeout=1) as resp:
            return set(json.load(resp)["models"]) == {"portraits", "cifake", "video", "texture", "speech"}
    except (OSError, ValueError, KeyError, TypeError):
        return False


def open_when_ready():
    for _ in range(60):
        if running():
            webbrowser.open(URL)
            return
        sleep(0.5)


if __name__ == "__main__":
    print("VerifAI runs at", URL)
    if running():
        webbrowser.open(URL)
    else:
        import uvicorn
        print("Keep this window open while using VerifAI. Press Ctrl+C to stop.")
        Thread(target=open_when_ready, daemon=True).start()
        uvicorn.run("server:app", host="127.0.0.1", port=8787)