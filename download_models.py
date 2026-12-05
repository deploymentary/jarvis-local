"""Downloads everything JARVIS needs, once. After this it never needs the internet."""
import json
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
SETTINGS = json.loads((HERE / "settings.json").read_text(encoding="utf-8"))
MODELS = HERE / "models"
MODELS.mkdir(exist_ok=True)
BASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
for name in ("kokoro-v1.0.onnx", "voices-v1.0.bin"):
    if not (MODELS / name).exists():
        print(f"  voice file {name}...")
        urllib.request.urlretrieve(BASE + name, MODELS / name)

import openwakeword.utils  # noqa: E402
openwakeword.utils.download_models([SETTINGS["wake_word"]])

from faster_whisper import WhisperModel  # noqa: E402
WhisperModel(SETTINGS["speech_to_text_model"], device="cpu", compute_type="int8")  # downloads the ears

import ollama  # noqa: E402
print(f"  AI brain {SETTINGS['model']}...")
ollama.pull(SETTINGS["model"])
print("  all downloaded")
