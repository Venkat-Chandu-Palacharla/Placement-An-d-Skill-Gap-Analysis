import os
import shutil
import subprocess
import threading
from pathlib import Path

from app import create_app

app = create_app()


def open_chrome():
    url = "http://127.0.0.1:5000"
    candidates = [
        shutil.which("chrome"),
        str(Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "Google/Chrome/Application/chrome.exe"),
        str(Path(os.environ.get("ProgramFiles(x86)", "C:/Program Files (x86)")) / "Google/Chrome/Application/chrome.exe"),
        str(Path(os.environ.get("LOCALAPPDATA", "")) / "Google/Chrome/Application/chrome.exe"),
    ]
    executable = next((candidate for candidate in candidates if candidate and Path(candidate).is_file()), None)
    if executable:
        subprocess.Popen([executable, url])
    else:
        print("Chrome was not found. Open http://127.0.0.1:5000 in your browser.")


if __name__ == "__main__":
    threading.Timer(1, open_chrome).start()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")), debug=False, use_reloader=False)
