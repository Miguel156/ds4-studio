@echo off
cd /d "%~dp0"
if exist "assets\DS4-Studio-1.1.0.exe" (
  start "" "assets\DS4-Studio-1.1.0.exe" --open-window
) else if exist ".venv\Scripts\pythonw.exe" (
  start "" ".venv\Scripts\pythonw.exe" "launch.py"
) else (
  python "launch.py"
)
