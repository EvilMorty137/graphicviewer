# -*- mode: python ; coding: utf-8 -*-

from pathlib import Path
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

root = Path.cwd()
src = root / "src"

hiddenimports = []
hiddenimports += collect_submodules("pyvista")
hiddenimports += collect_submodules("pyvistaqt")
hiddenimports += collect_submodules("vtkmodules")

datas = []
datas += collect_data_files("pyvista")
datas += collect_data_files("pyvistaqt")

a = Analysis(
    [str(src / "graphicviewer" / "main.py")],
    pathex=[str(src)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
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
    name="GraphicViewer",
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
)

app = BUNDLE(
    exe,
    name="GraphicViewer.app",
    icon=None,
    bundle_identifier="com.graphicviewer.app",
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="GraphicViewer",
)
