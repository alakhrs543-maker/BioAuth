# BioAuth Privacy Policy (Local-Only Beta)

**Last updated:** 2026-04-06  
**Product:** BioAuth Desktop (Windows)

## Summary (Plain Language)

BioAuth is a *local* desktop security app that learns your typing/mouse dynamics and uses them to estimate risk during a session. The app can warn you and may lock the workstation if risk becomes high.

## What data is collected

BioAuth can collect the following **on your device**:

- **Keyboard dynamics**: timing + key events used to build behavioral features.  
  - For privacy, BioAuth stores **hashed key identifiers** (not raw characters) in encrypted logs.
- **Mouse dynamics**: movement/click events (x/y, timestamps) used to build behavioral features.
- **Session metadata**: timestamps, counts, and decisions (legit/suspicious/intruder).
- **Local account data**: username/display name and password verifier (PBKDF2).

## What is NOT collected

- No cloud upload by default.
- No remote telemetry by default.
- No screen capture, microphone, camera, or clipboard collection.

## Where data is stored

BioAuth stores data per Windows user under:

- `%LOCALAPPDATA%\\BioAuth\\`

This includes:

- `data\\` (sessions, control state, settings)
- `models\\` (trained models, integrity hashes, encrypted key material)

## Encryption & key protection

- Session CSV logs are encrypted at rest using Fernet.
- On Windows, the encryption key is protected with **DPAPI** and tied to your Windows user.

## Decisions & workstation locking

When you start a protected session, BioAuth evaluates risk periodically. If risk is very high (or repeated high risk), BioAuth may call the Windows lock operation.

## Data retention & deletion

Data remains on your device until you delete it from inside the app (or manually remove `%LOCALAPPDATA%\\BioAuth\\`).

## Contact / support

For support and updates, see the project repository:

- `https://github.com/alakhrs543-maker/BioAuth`

