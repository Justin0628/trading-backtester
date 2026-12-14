@echo off
chcp 65001 >nul
echo === Stock project setup (Windows) ===
where python >nul 2>nul
if errorlevel 1 (
  echo [X] Python not found. Install it from https://www.python.org/downloads/
  echo     IMPORTANT: tick "Add python.exe to PATH" during install, then run this again.
  pause
  exit /b 1
)
python --version
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if not exist data mkdir data
echo.
echo === Done. Next: python download_data.py ===
pause
