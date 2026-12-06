# -*- mode: python ; coding: utf-8 -*-
import os
from PyInstaller.utils.hooks import collect_submodules

block_cipher = None

webui_files = []
webui_dir = os.path.join(os.getcwd(), "webui")
for root, dirs, files in os.walk(webui_dir):
    for f in files:
        src = os.path.join(root, f)
        rel = os.path.relpath(src, os.getcwd())
        dst = os.path.dirname(rel.replace("\\", "/"))
        webui_files.append((src, dst))

extra_files = []
for name in ("logo.ico", "update.json", "SB3Updater.exe"):
    if os.path.exists(name):
        extra_files.append((name, "."))

hiddenimports = [
    "webview",
    "webview.platforms.winforms",
    "webview.platforms.edgechromium",
    "clr",
    "requests",
    "pypresence",
    "pystray",
    "pystray._win32",
    "win32api",
    "win32con",
    "win32gui",
    "session_extract",
    "science_client",
    "updater",
]
hiddenimports += collect_submodules("webview")
hiddenimports += collect_submodules("pystray")

a = Analysis(
    ["mina.py"],
    pathex=[os.getcwd()],
    binaries=[],
    datas=webui_files + extra_files,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tkinter.test", "test", "unittest"],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="SB3QuestCompleter",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon="logo.ico" if os.path.exists("logo.ico") else None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="SB3QuestCompleter",
)
