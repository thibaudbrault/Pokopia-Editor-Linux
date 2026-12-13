# PyInstaller folder build used by build-appimage.sh (paths are relative to this file).
import os
ROOT = os.path.abspath(os.path.join(SPECPATH, '..', '..'))
from PyInstaller.utils.hooks import collect_submodules
a = Analysis(
    [os.path.join(ROOT, 'pokopia_gui.py')],
    pathex=[ROOT],
    datas=[(os.path.join(ROOT, 'data'), 'data'), (os.path.join(ROOT, 'mods'), 'mods'),
           (os.path.join(ROOT, 'LICENSE'), '.')]
          + ([(os.path.join(ROOT, 'build_info.json'), '.')] if os.path.exists(os.path.join(ROOT, 'build_info.json')) else []),
    hiddenimports=collect_submodules('gui'),
    excludes=['tkinter', 'unittest', 'pydoc', 'test'],
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='PokopiaEditor', console=False, upx=False, strip=False)
coll = COLLECT(exe, a.binaries, a.datas, name='PokopiaEditor', upx=False, strip=False)
