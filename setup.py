"""One-time setup: installs packages and downloads the free voice models.

    python setup.py            (Python 3.13 recommended)

- If an NVIDIA graphics card is found, installs the CUDA build of PyTorch so the expressive
  Chatterbox voice runs fast (on Windows the normal PyTorch download is CPU-only).
- Chatterbox (~3 GB) and the Whisper checker (~0.5 GB) download automatically the first time
  you render with them.
"""
import shutil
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
        pip = [sys.executable, "-m", "pip", "install"]
        subprocess.check_call(pip + ["--upgrade", "pip"])
        if shutil.which("nvidia-smi"):
            print("NVIDIA GPU found - installing PyTorch with CUDA (fast voices)...")
            subprocess.check_call(pip + ["torch==2.6.0", "torchaudio==2.6.0", "--index-url",
                                         "https://download.pytorch.org/whl/cu124"])
        subprocess.check_call(pip + ["-r", os.path.join(ROOT, "requirements.txt")])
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
