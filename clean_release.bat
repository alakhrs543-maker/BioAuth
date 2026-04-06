@echo off
setlocal

REM Deletes local build artifacts and runtime data (safe for release prep).
REM This does NOT affect AppData storage used by installed builds.

cd /d "%~dp0"

echo Cleaning local artifacts...

for %%D in (__pycache__ build dist data models) do (
  if exist "%%D" (
    echo - Removing %%D
    rmdir /s /q "%%D"
  )
)

echo Done.
endlocal

