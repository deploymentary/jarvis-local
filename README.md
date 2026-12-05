# JARVIS on your PC — free, 100% local, no API key

Say **"Hey Jarvis"** and an AI on your own PC answers out loud and does safe things for you: open apps, write a note in
Notepad, set a timer, find a file. No internet after setup, no API key, no account, no subscription.

| Part | What it does | Runs on |
|---|---|---|
| Ears | hears "Hey Jarvis" (openWakeWord), turns your speech into text (faster-whisper) | your CPU |
| Brain | decides what to say or which action to take (a local AI model in Ollama) | your graphics card |
| Hands | the only actions it's allowed to do (`tools.py`) | your PC |
| Voice | speaks the answer (Kokoro) | your CPU |

## What you need
- Windows 10 or 11, a microphone and speakers (a headset works best)
- Tested on a graphics card with **8 GB of VRAM** (it uses about 4 GB). With no graphics card it still works, but each
  reply takes about 10 seconds instead of 2.
- About 5 GB of free disk space

## Install (once, about 10 minutes)
1. Install **Ollama** from [ollama.com](https://ollama.com).
2. Install **Python** from [python.org](https://www.python.org/downloads/) (the big Download button, the Python install
   manager). Setup then gets Python 3.12 for JARVIS by itself (the newest Python doesn't work with the voice part yet).
   If you have an older Python without `py install`, setup tells you to install Python 3.12 instead.
3. Download this project: green **Code** button → **Download ZIP**, then right-click the ZIP → **Extract All**.
4. Open the extracted folder and double-click **`setup.bat`**.

When it says Done, there's a **JARVIS** shortcut on your desktop. Double-click it and say **"Hey Jarvis"**.
From now on you can turn the internet off: everything is on your PC.

## Things to try
- "Hey Jarvis, open Notepad and write a shopping list: milk, eggs and bread."
- "Hey Jarvis, set a ten minute timer for tea."
- "Hey Jarvis, find my resume."
- While it's talking, say **"Hey Jarvis"** again to cut it off.

## Make it yours
- **Voice, name, AI model:** right-click `settings.json` → Open with → Notepad, change a value, save, and restart JARVIS.
  (The name is what it calls itself; you still wake it with "Hey Jarvis".) Voices: `bm_george`, `bm_lewis` (British male),
  `bf_emma` (British female), `am_michael` (American male), `af_heart` (American female) and more in the Kokoro list.
- **Add your own job:** right-click `tools.py` → Open with → Notepad, copy one of the small functions, give it a new name
  and description, and change what it does. JARVIS picks it up the next time it starts; the AI reads the description
  to know when to use it.

## Is it really local?
Turn the Wi-Fi on, open **Resource Monitor → Network**, tick `ollama.exe` and `python.exe`, and talk to JARVIS: their
only connections are to `127.0.0.1` (your PC talking to itself).

## Safety
JARVIS can only do what's in `tools.py`. There's no tool to delete files, type passwords or run commands, so it can't
do those even if asked.

Made for the Deploymentary YouTube channel. MIT licence.
