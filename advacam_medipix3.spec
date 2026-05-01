# -*- mode: python ; coding: utf-8 -*-

block_cipher = None


a = Analysis(
    ['advacam_interface.py'],
    pathex=['.'],
    binaries=[],
    datas=[
        ('advacam.ico', '.'),
        ('acquisition_common_submodule/*', 'acquisition_common_submodule'),
        ('pixetpro_py/**/*', 'pixetpro_py'),
    ],
    hiddenimports=[],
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
    name='Advacam Medipix3 interface',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
    icon='advacam.ico',
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='Advacam Medipix3 interface'
)
