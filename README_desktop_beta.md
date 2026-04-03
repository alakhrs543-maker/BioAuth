# BioAuth Desktop Beta

BioAuth Desktop Beta is a local desktop application for behavioral protection.
It lets each user create a local account, complete a short enrollment flow, train a personal behavioral profile, and then run protected sessions.

## Run

```bash
pip install -r requirements.txt
python desktop_app.py
```

## Build EXE (Windows)

```bat
build_exe.bat
```

Output executable:

`dist\BioAuth\BioAuth.exe`

## Build Installer (Windows)

1) Install Inno Setup 6:  
https://jrsoftware.org/isdl.php

2) Run:

```bat
build_installer.bat
```

Output setup package:

`installer\BioAuthDesktopSetup_1.0.0.exe`

## Quick use

1. Create an account.
2. Sign in.
3. Run **3 enrollment sessions**.
4. Click **Train my profile**.
5. Start a **protected session**.
6. When finished, click **Stop current session**.

## Notes

- Pressing **Esc** also stops the active logger session.
- Keyboard content is not stored as plain text. Keys are hashed before logging.
- User data is stored locally in the `data/` folder.
