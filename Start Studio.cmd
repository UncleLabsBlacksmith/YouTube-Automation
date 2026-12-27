@echo off
cd /d "%~dp0"
if exist "C:\Python315\python.exe" (
  "C:\Python315\python.exe" app.py
) else (
  python app.py
)
if errorlevel 1 pause
