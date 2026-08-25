# -*- mode: python ; coding: utf-8 -*-
import os

from PyInstaller.utils.hooks import collect_data_files

block_cipher = None

PROJECT_ROOT = os.path.abspath(os.path.join(SPECPATH, '..'))

mediapipe_datas = collect_data_files('mediapipe')

a = Analysis(
    ['../poise/main.py'],
    pathex=[PROJECT_ROOT],
    binaries=[],
    datas=[
        ('../models/pose_landmarker_lite.task', 'models'),
        ('../config/config.yaml', 'config'),
        ('../poise/assets/*.svg', 'poise/assets'),
        ('../common/assets/icons/*.svg', 'common/assets/icons'),
    ] + mediapipe_datas,
    hiddenimports=[
        'plyer.platforms.win.notification',
        'mediapipe',
        'mediapipe.tasks',
        'mediapipe.tasks.python',
        'mediapipe.tasks.python.vision',
        'mediapipe.tasks.python.components',
        'mediapipe.tasks.python.core',
        'common',
        'common.paths',
        'common.version',
        'common.theme',
        'common.preferences',
        'common.components',
        'common.icons',
        'poise',
        'poise.main',
        'poise.window',
        'poise.stats',
        'client',
        'client.main',
        'src',
        'src.orchestrator.engine',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['yoga', 'align'],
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
    name='Poise',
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
    icon=['poise.ico'],
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='Poise',
)
