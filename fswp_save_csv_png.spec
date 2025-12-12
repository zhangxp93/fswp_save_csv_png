# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

a = Analysis(
    ['fswp_save_csv_png_pyqt6.py'],
    pathex=['D:\\cursor\\fswp_save_csv_png'],
    binaries=[],
    datas=[('config.yaml', '.'), ('fswp_app_config.json', '.')],  # 添加必要的数据文件
    hiddenimports=['numpy', 'PyQt6', 'Fswp', 'ts760_set'],  # 添加隐式导入的模块
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)
exe = EXE(
    pyz,
    a.scripts,
    [],
    a.binaries,
    a.zipfiles,
    a.datas,
    name='fswp_save_csv_png',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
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
    name='fswp_save_csv_png',
)