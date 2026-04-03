@echo off
setlocal
cd /d "%~dp0"

echo [1/4] Installing dependencies...
python -m pip install -r requirements.txt
if errorlevel 1 goto :fail

echo [2/4] Cleaning previous build output...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

echo [3/4] Building executable...
python -m PyInstaller --noconfirm BioAuth.spec
if errorlevel 1 goto :fail

echo [4/4] Build complete.
echo EXE path: %cd%\dist\BioAuth\BioAuth.exe
exit /b 0

:fail
echo Build failed.
exit /b 1
