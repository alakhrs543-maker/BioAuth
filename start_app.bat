@echo off
cd /d "%~dp0"
if exist "dist\BioAuth\BioAuth.exe" (
    start "" "dist\BioAuth\BioAuth.exe"
) else (
    python -m pip install -r requirements.txt
    python desktop_app.py
)
