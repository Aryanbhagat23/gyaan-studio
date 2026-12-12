"""One-time setup: installs packages and downloads the free Kokoro voice model (~350 MB).

    python setup.py
"""
import os
import subprocess
import sys
import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
MODELS = os.path.join(ROOT, "models")
BASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
FILES = ["kokoro-v1.0.onnx", "voices-v1.0.bin"]


def main():
    if sys.version_info < (3, 10):
        sys.exit("Python 3.10 or newer is needed.")
    if "--skip-pip" not in sys.argv:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", os.path.join(ROOT, "requirements.txt")])
    os.makedirs(MODELS, exist_ok=True)
    for name in FILES:
        dst = os.path.join(MODELS, name)
        if os.path.exists(dst) and os.path.getsize(dst) > 1_000_000:
            print("ok  ", name)
            continue
        print("downloading", name, "...")
        urllib.request.urlretrieve(BASE + name, dst + ".part")
        os.replace(dst + ".part", dst)
        print("ok  ", name)
    print("\nAll set. Start the website with:  python app.py")


if __name__ == "__main__":
    main()
