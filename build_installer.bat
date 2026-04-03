@echo off
setlocal
cd /d "%~dp0"

echo [1/3] Checking EXE build output...
if exist "dist\BioAuth\BioAuth.exe" (
  echo Existing EXE found. Skipping rebuild to avoid file-lock issues.
) else (
  echo EXE not found. Building with PyInstaller...
  call build_exe.bat
  if errorlevel 1 goto :fail
)

echo [2/3] Locating Inno Setup compiler...
set "ISCC_EXE="
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC_EXE=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC_EXE=%ProgramFiles%\Inno Setup 6\ISCC.exe"

if "%ISCC_EXE%"=="" (
  where iscc >nul 2>&1
  if not errorlevel 1 set "ISCC_EXE=iscc"
)

if "%ISCC_EXE%"=="" (
  echo Inno Setup Compiler not found.
  echo Install Inno Setup 6, then run this script again.
  echo Download: https://jrsoftware.org/isdl.php
  exit /b 1
)

echo [3/3] Building setup installer...
"%ISCC_EXE%" "BioAuthInstaller.iss"
if errorlevel 1 goto :fail

echo Installer created in: %cd%\installer
exit /b 0

:fail
echo Installer build failed.
exit /b 1
