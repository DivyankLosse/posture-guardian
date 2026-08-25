# -*- mode: python ; coding: utf-8 -*-
import os

from PyInstaller.utils.hooks import collect_data_files

block_cipher = None

PROJECT_ROOT = os.path.abspath(os.path.join(SPECPATH, '..'))

mediapipe_datas = collect_data_files('mediapipe')

a = Analysis(
    ['../align/main.py'],
    pathex=[PROJECT_ROOT],
    binaries=[],
    datas=[
        ('../models/pose_landmarker_lite.task', 'models'),
        ('../yoga/poses/pose_library.yaml', 'yoga/poses'),
        ('../yoga/programmes/programmes.yaml', 'yoga/programmes'),
        ('../yoga/poses/images/*.svg', 'yoga/poses/images'),
        ('../align/assets/*.svg', 'align/assets'),
        ('../common/assets/icons/*.svg', 'common/assets/icons'),
    ] + mediapipe_datas,
    hiddenimports=[
        'PySide6.QtTextToSpeech',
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
        'yoga.ui.pose_browser',
        'align',
        'align.main',
        'align.onboarding',
        'align',
        'align.main',
        'align.onboarding',
        'yoga',
        'yoga.ui.yoga_mode_window',
        'yoga.poses.loader',
        'yoga.pose_extraction.full_body_extractor',
        'yoga.programmes', 'yoga.programmes.loader',
        'yoga.programmes.models', 'yoga.programmes.progress',
        'yoga.programmes.sequence',
        'yoga.history', 'yoga.history.practice_log', 'yoga.history.streak',
        'yoga.ui.history_window', 'yoga.ui.programme_shelf',
        'yoga.voice.coach', 'yoga.timing.hold_timer',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['client', 'src', 'poise'],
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
    name='Align',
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
    icon=['align.ico'],
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='Align',
)
