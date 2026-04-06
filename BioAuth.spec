# -*- mode: python ; coding: utf-8 -*-

import os
import tkinter


def _tk_datas():
    tcl = tkinter.Tcl()
    tcl_dir = tcl.eval("info library")
    tk_dir = os.path.join(os.path.dirname(tcl_dir), "tk8.6")
    datas = []
    if os.path.isdir(tcl_dir):
        datas.append((tcl_dir, "_tcl_data"))
    if os.path.isdir(tk_dir):
        datas.append((tk_dir, "_tk_data"))
    return datas


a = Analysis(
    ['desktop_app.py'],
    pathex=[],
    binaries=[],
    datas=_tk_datas() + [
        ("PRIVACY_POLICY.md", "."),
        ("EULA.txt", "."),
    ],
    hiddenimports=['pynput.keyboard._win32', 'pynput.mouse._win32'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='BioAuth',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    icon='bioauth.ico',
    version='version_info.txt',
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='BioAuth',
)
