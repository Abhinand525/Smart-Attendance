# -*- mode: python ; coding: utf-8 -*-
import os
import sys
from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs

# Collect cv2 binaries and data
cv2_binaries = collect_dynamic_libs('cv2')
cv2_datas = collect_data_files('cv2')

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=cv2_binaries,
    datas=[
        ('data', 'data'),
        ('database', 'database'),
        ('ui', 'ui'),
        ('core', 'core'),
        ('app_icon.ico', '.'),
    ] + cv2_datas + collect_data_files('facenet_pytorch'),
    hiddenimports=[
        'cv2',
        'PIL._tkinter_finder',
        'sklearn.utils._cython_blas',
        'sklearn.neighbors.typedefs',
        'sklearn.neighbors.quad_tree',
        'sklearn.tree._utils',
        'scipy.special.cython_special',
        'pkg_resources.py2_warn',
    ],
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
    name='SmartAttendance',
    icon='app_icon.ico',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=True,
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
    name='SmartAttendance',
)
