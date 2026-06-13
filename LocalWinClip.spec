# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for LocalWinClip (onedir, no console)."""

from PyInstaller.utils.hooks import collect_all

block_cipher = None

llama_datas, llama_binaries, llama_hiddenimports = collect_all("llama_cpp")

a = Analysis(
    ["localwinclip/__main__.py"],
    pathex=[],
    binaries=llama_binaries,
    datas=llama_datas + [("localwinclip/icon.ico", "localwinclip")],
    hiddenimports=llama_hiddenimports
    + [
        "keyboard",
        "pystray",
        "pystray._win32",
        "PIL",
        "PIL.Image",
        "pyperclip",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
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
    name="LocalWinClip",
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
    icon="localwinclip/icon.ico",
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="LocalWinClip",
)
