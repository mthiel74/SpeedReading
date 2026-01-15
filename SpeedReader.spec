# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec file for Speed Reader macOS application.
"""

import sys
from pathlib import Path

block_cipher = None

a = Analysis(
    ['speed_reader.py'],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=['pypdf', 'docx'],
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
    name='SpeedReader',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=True,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='SpeedReader',
)

app = BUNDLE(
    coll,
    name='SpeedReader.app',
    icon='icon.icns',
    bundle_identifier='com.speedreader.app',
    info_plist={
        'CFBundleName': 'SpeedReader',
        'CFBundleDisplayName': 'Speed Reader',
        'CFBundleVersion': '1.0.0',
        'CFBundleShortVersionString': '1.0.0',
        'NSHighResolutionCapable': True,
        'LSMinimumSystemVersion': '10.13.0',
        'NSHumanReadableCopyright': 'Copyright © 2024 Speed Reader. MIT License.',
    },
)
