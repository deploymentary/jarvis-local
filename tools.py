"""The only things JARVIS is allowed to do. The AI model can ask for one of these; this code does the work.
There is no tool to delete files, type passwords, or run commands, so the model can't ask for that.
To add your own job: copy one of the functions below, give it a new name and description, and change what it does.
JARVIS picks up every function in this file by itself the next time it starts."""
import os
import subprocess
import threading
from pathlib import Path

HOME = Path.home()
DRY_RUN = False      # tests set this to True: tools report what they would do instead of doing it
LOG = []             # every tool call, for the tests
on_timer_done = None  # jarvis.py sets this so a finished timer is spoken out loud

# Apps JARVIS may open (name it hears -> program). Add your own here, for example:  "word": "winword.exe",
APPS = {
    "notepad": "notepad.exe",
    "calculator": "calc.exe",
    "paint": "mspaint.exe",
    "file explorer": "explorer.exe",
    "explorer": "explorer.exe",
}


def _did(action: str) -> str:
    LOG.append(action)
    return action


def open_app(name: str) -> str:
    """Open an app on this PC, for example calculator, paint or file explorer.
    To write something (a list, a note) use write_note instead: it opens Notepad with the text in it.

    Args:
        name: the app's name, for example "calculator"
    """
    exe = APPS.get(name.lower().strip())
    if not exe:
        return f"I'm not allowed to open {name}. I can open: {', '.join(sorted(set(APPS)))}."
    if not DRY_RUN:
        os.startfile(exe)  # Windows finds installed apps like winword.exe by name
    return _did(f"opened {name}")


def write_note(title: str, text: str) -> str:
    """Write text into Notepad: a shopping list, a note, a to-do list. Opens Notepad with the text already in it.
    Use this whenever the user asks to write, note down or make a list, even if they also say "open Notepad".

    Args:
        title: a short file name for the note, for example "shopping list"
        text: the full text of the note, one item per line
    """
    from jarvis import SETTINGS  # the notes folder comes from settings.json
    folder = HOME / SETTINGS["notes_folder"]
    safe = "".join(c for c in title if c.isalnum() or c in " -_").strip() or "note"
    path = folder / f"{safe}.txt"
    if not DRY_RUN:
        folder.mkdir(parents=True, exist_ok=True)
        path.write_text(text.strip() + "\n", encoding="utf-8")
        subprocess.Popen(["notepad.exe", str(path)])
    return _did(f"wrote '{safe}' with {len(text.strip().splitlines())} lines")


def set_timer(minutes: float, label: str = "timer") -> str:
    """Start a countdown timer. JARVIS says when it's done.

    Args:
        minutes: how many minutes, for example 10
        label: what the timer is for, for example "tea"
    """
    def done():
        if on_timer_done:
            on_timer_done(f"Your {label} timer is done.")
    if not DRY_RUN:
        threading.Timer(float(minutes) * 60, done).start()
    return _did(f"timer set for {minutes:g} minutes ({label})")


def find_file(name: str) -> str:
    """Find a file in Documents, Desktop or Downloads by part of its name, and show it in File Explorer.

    Args:
        name: part of the file name, for example "resume"
    """
    words = name.lower().split()
    for folder in ("Documents", "Desktop", "Downloads"):
        root = HOME / folder
        if not root.exists():
            continue
        for path in root.rglob("*"):
            if path.is_file() and all(w in path.name.lower() for w in words):
                if not DRY_RUN:
                    subprocess.Popen(["explorer.exe", "/select,", str(path)])
                return _did(f"found {path.name} in {folder}")
    return _did(f"no file matching '{name}'")


import inspect  # noqa: E402
# every function written in this file (names not starting with _) is a job JARVIS may ask for
TOOLS = [f for n, f in list(globals().items()) if inspect.isfunction(f) and f.__module__ == __name__ and not n.startswith('_')]
BY_NAME = {f.__name__: f for f in TOOLS}
