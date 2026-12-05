@echo off
rem JARVIS setup: run this once, in the JARVIS folder. Needs Python 3.12 and Ollama installed first.
cd /d "%~dp0"
echo.
echo === JARVIS setup ===
where py >nul 2>&1
if errorlevel 1 (
  echo.
  echo Python was not found. Install it from python.org (the big yellow Download button^),
  echo then run this file again.
  pause
  exit /b 1
)
py -3.12 -c "import sys" >nul 2>&1
if %errorlevel% equ 0 goto :have312
echo Getting Python 3.12 for JARVIS (its voice needs 3.12, not the newest Python)...
py install -y 3.12
py -3.12 -c "import sys" >nul 2>&1
if %errorlevel% equ 0 goto :have312
echo.
echo Could not get Python 3.12. Install "Python 3.12" from python.org, then run this file again.
pause
exit /b 1
:have312
where ollama >nul 2>&1
if errorlevel 1 (
  echo.
  echo Ollama was not found. Install it from ollama.com, then run this file again.
  pause
  exit /b 1
)
echo [1/4] Making a private folder for JARVIS's parts (virtual environment)...
py -3.12 -m venv .venv
if %errorlevel% neq 0 goto :fail
echo [2/4] Installing the parts (ears, voice, wake word). This takes a few minutes...
.venv\Scripts\python -m pip install --upgrade pip -q
.venv\Scripts\python -m pip install -r requirements.txt -q || goto :fail
echo [3/4] Downloading the voice, the "Hey Jarvis" detector and the AI brain (about 4 GB)...
.venv\Scripts\python download_models.py || goto :fail
echo [4/4] Putting a JARVIS shortcut on your desktop...
powershell -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Desktop')+'\JARVIS.lnk');$s.TargetPath='%~dp0start-jarvis.bat';$s.WorkingDirectory='%~dp0';$s.Save()"
echo.
echo Done. A JARVIS shortcut is on your desktop. Double-click it, then say "Hey Jarvis".
pause
exit /b 0
:fail
echo.
echo Something went wrong above. Copy the red error into the comments and I'll help.
pause
exit /b 1
