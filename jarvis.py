"""JARVIS: a voice assistant that runs 100% on your own PC.
  ears  = openWakeWord ("Hey Jarvis") + faster-whisper (speech -> text)
  brain = a local AI model in Ollama (decides what to say, or which tool to use)
  hands = tools.py (the only actions it's allowed to do)
  voice = Kokoro (text -> speech)
Nothing is sent to the internet. Say "Hey Jarvis" while it's talking to cut it off.
The "name" in settings.json is what it calls itself; the wake word stays "Hey Jarvis" (a ready-made detector)."""
import json
import queue
import re
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # the Windows console can't print every character
SETTINGS = json.loads((HERE / "settings.json").read_text(encoding="utf-8"))
RATE = 16000          # microphone samples per second
CHUNK = 1280          # 80 ms of audio, what the wake word model wants
SYSTEM = (
    f"You are {SETTINGS['name']}, a friendly voice assistant running on the user's own Windows PC, fully offline. "
    "Reply in one or two short spoken sentences: no markdown, no lists, no emojis. "
    "When the user asks you to do something on the PC, use a tool. If no tool fits, say so politely. "
    "After a tool runs, confirm what you did in a few words. "
    "Only offer what your tools can do; never claim other abilities."
)


def system_prompt() -> str:
    """The instructions, plus an accurate list of the jobs in tools.py (so JARVIS describes itself truthfully)."""
    import tools
    jobs = "; ".join(f"{f.__name__}: {(f.__doc__ or '').strip().splitlines()[0]}" for f in tools.TOOLS)
    apps = ", ".join(sorted(set(tools.APPS)))
    return SYSTEM + f" Your jobs: {jobs}. Apps you can open: {apps}."

_whisper = _kokoro = _wake = None


def ears():
    global _whisper, _wake
    if _whisper is None:
        from faster_whisper import WhisperModel
        from openwakeword.model import Model
        # speech-to-text runs on the CPU, so the graphics card's memory stays free for the AI model
        _whisper = WhisperModel(SETTINGS["speech_to_text_model"], device="cpu", compute_type="int8")
        _wake = Model(wakeword_models=[SETTINGS["wake_word"]], inference_framework="onnx")
    return _whisper, _wake


def voice():
    global _kokoro
    if _kokoro is None:
        from kokoro_onnx import Kokoro
        _kokoro = Kokoro(str(HERE / "models" / "kokoro-v1.0.onnx"), str(HERE / "models" / "voices-v1.0.bin"))
        if SETTINGS["voice"] not in _kokoro.get_voices():
            print(f"Voice '{SETTINGS['voice']}' not found, using bm_george. Voices: {', '.join(sorted(_kokoro.get_voices()))}")
            SETTINGS["voice"] = "bm_george"
    return _kokoro


def heard_wake_word(chunk: np.ndarray) -> bool:
    _, wake = ears()
    scores = wake.predict(chunk)
    return max(scores.values()) > 0.5


def transcribe(audio: np.ndarray) -> str:
    whisper, _ = ears()
    segments, _ = whisper.transcribe(audio.astype(np.float32) / 32768.0, language="en", beam_size=1, vad_filter=True)
    return " ".join(s.text.strip() for s in segments).strip()


def think(text: str, history: list) -> str:
    """Send what the user said to the local model; run any tool it asks for; return the spoken reply."""
    import ollama
    import tools
    history.append({"role": "user", "content": text})
    for _ in range(3):  # at most a few tool rounds
        reply = ollama.chat(model=SETTINGS["model"], messages=[{"role": "system", "content": system_prompt()}] + history,
                            tools=tools.TOOLS, think=False, keep_alive="30m",
                            options={"num_gpu": 0} if SETTINGS.get("cpu_only") else None)
        msg = reply.message
        history.append(msg)
        if not msg.tool_calls:
            return clean(msg.content or "")
        for call in msg.tool_calls:
            fn = tools.BY_NAME.get(call.function.name)
            result = fn(**call.function.arguments) if fn else f"No tool called {call.function.name}."
            history.append({"role": "tool", "content": str(result), "tool_name": call.function.name})
    return "Done."


def clean(text: str) -> str:
    """Drop emojis and markdown symbols the voice shouldn't read out."""
    text = re.sub(r"[^\w\s.,!?;:'\"()%&/+-]", "", text)
    return re.sub(r"\s+", " ", text).strip()


def sentences(text: str):
    return [s for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s]


def say(text: str, mic: "queue.Queue | None" = None) -> bool:
    """Speak sentence by sentence. Returns False if the user cut it off by saying the wake word."""
    import sounddevice as sd
    kokoro = voice()
    for sentence in sentences(text):
        samples, sr = kokoro.create(sentence, voice=SETTINGS["voice"], speed=SETTINGS["voice_speed"], lang="en-gb")
        sd.play(samples, sr)
        end = time.time() + len(samples) / sr
        while time.time() < end:
            if mic is not None:
                try:
                    if heard_wake_word(mic.get(timeout=0.05)):
                        sd.stop()
                        return False
                except queue.Empty:
                    pass
            else:
                time.sleep(0.05)
    sd.wait()
    return True


def level(chunk: np.ndarray) -> float:
    return float(np.sqrt(np.mean(chunk.astype(np.float32) ** 2)))


def beep():
    """A short soft tone that says 'I'm listening' without talking over you."""
    import sounddevice as sd
    t = np.arange(int(0.12 * 24000)) / 24000
    sd.play((0.15 * np.sin(2 * np.pi * 880 * t) * np.hanning(t.size)).astype(np.float32), 24000)


def record_command(mic: "queue.Queue", room: float) -> np.ndarray:
    """Keep everything said right after the wake word. Waits up to 5 s for you to start talking,
    then stops after about a second of quiet (at most 12 seconds)."""
    loud = max(room * 4, 400)
    chunks, quiet, started, spoken = [], 0, False, 0
    while len(chunks) < int(12 * RATE / CHUNK):
        chunk = mic.get()
        chunks.append(chunk)
        if level(chunk) >= loud:
            started, quiet = True, 0
            spoken += 1
        elif started:
            quiet += 1
            if quiet > 11:  # ~0.9 s of quiet after speech
                break
        elif len(chunks) > int(5 * RATE / CHUNK):  # nobody spoke
            return np.zeros(0, dtype=np.int16)
    if spoken < 6:  # less than ~0.5 s of speech (e.g. just the end of "Hey Jarvis"): not a request
        return np.zeros(0, dtype=np.int16)
    return np.concatenate(chunks)


def main():
    import sounddevice as sd
    import tools
    mic: queue.Queue = queue.Queue()
    tools.on_timer_done = lambda text: say(text)
    print(f"Loading {SETTINGS['name']} (first start takes a minute)...")
    ears(); voice()
    think("Say hello in five words.", [])  # loads the AI model into the graphics card now, not on the first question
    history: list = []
    room = 300.0  # how loud the room is when nobody talks (learned while listening)
    with sd.InputStream(samplerate=RATE, channels=1, dtype="int16", blocksize=CHUNK,
                        callback=lambda data, *_: mic.put(data[:, 0].copy())):
        print("Listening for 'Hey Jarvis'... (Ctrl+C to quit)")  # the wake word stays "Hey Jarvis" whatever the name
        while True:
            chunk = mic.get()
            room = 0.98 * room + 0.02 * min(level(chunk), room * 2)
            if not heard_wake_word(chunk):
                continue
            while True:  # one conversation turn; loops again if the user cuts the answer off
                ears()[1].reset()  # forget the wake word just heard, or JARVIS would cut itself off when it starts talking
                beep()
                audio = record_command(mic, room)  # nothing is thrown away: "Hey Jarvis, open Notepad..." in one breath works
                text = transcribe(audio) if audio.size else ""
                if not text:
                    break
                print(f"You: {text}")
                reply = think(text, history)
                del history[:-12]  # keep only the recent conversation
                print(f"{SETTINGS['name']}: {reply}")
                if say(reply, mic):
                    break
                print("(cut off)")
            _, wake = ears()
            wake.reset()
            with mic.mutex:  # drop what the mic heard while JARVIS was talking
                mic.queue.clear()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(0)
