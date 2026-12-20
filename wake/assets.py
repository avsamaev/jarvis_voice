"""Fetch third-party dependencies on demand, without committing binaries."""
from pathlib import Path
import hashlib,io,zipfile,subprocess
root=Path(__file__).parent
def get(url,digest):
    data=subprocess.check_output(["curl","-fsSL",url])
    if hashlib.sha256(data).hexdigest()!=digest:
        raise ValueError("Unexpected checksum for "+url)
    return data
apk=get("https://github.com/home-assistant/android/releases/download/2026.11.1/app-full-release.apk",
        "9c11abaf9e1b832894c49d806f66769ed76f99bac26cd1da029e2a9df227e41f")
model=get("https://raw.githubusercontent.com/TaterTotterson/Tater-Wake-Words/main/microWakeWordsV9/jarvis.tflite",
          "7e80c9366d1c53ccc73347b8dac493b5f9f81d0b034581d6a6af29db06457ac8")
lib="lib/arm64-v8a/libmicrowakeword.so"
(root/lib).parent.mkdir(parents=True,exist_ok=True)
(root/lib).write_bytes(zipfile.ZipFile(io.BytesIO(apk)).read(lib))
(root/"assets").mkdir(exist_ok=True)
(root/"assets/jarvis.tflite").write_bytes(model)
