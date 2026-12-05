# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['installer/setup.py'],
    pathex=[],
    binaries=[],
    datas=[('installer/payload.zip', '.'), ('installer/uninstall.bat.tpl', '.'), ('installer/uninstall.vbs.tpl', '.'), ('src/assets/icon.ico', '.'), ('src/assets/logo.png', '.')],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['tkinter', 'numpy', 'PySide6.QtWebEngineCore', 'PySide6.QtQuick', 'PySide6.QtPdf'],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='NET_SPEED_PRO_V1.0_Setup',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['src/assets/icon.ico'],
)
