# PyInstaller build for a single-file Linux binary.
#   python -m PyInstaller PokopiaEditor-linux.spec --noconfirm
# Output: dist/PokopiaEditor
from PyInstaller.utils.hooks import collect_submodules
a = Analysis(
    ['pokopia_gui.py'],
    pathex=['.'],
    datas=[('data', 'data'), ('mods', 'mods'), ('LICENSE', '.')],
    hiddenimports=collect_submodules('gui'),
    excludes=['tkinter', 'unittest', 'pydoc', 'test'],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, a.binaries, a.datas, [],
    name='PokopiaEditor',
    console=False,
    upx=False,
    strip=False,
)
