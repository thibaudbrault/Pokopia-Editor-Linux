# PyInstaller build for a single-file Linux binary.
#   python -m PyInstaller PokopiaEditor-linux.spec --noconfirm
# Output: dist/PokopiaEditor
a = Analysis(
    ['pokopia_gui.py'],
    pathex=['.'],
    datas=[('data', 'data'), ('mods', 'mods'), ('LICENSE', '.')],
    hiddenimports=[
        'gui.pages.overview', 'gui.pages.bag', 'gui.pages.residents', 'gui.pages.moves',
        'gui.pages.wardrobe', 'gui.pages.collection', 'gui.pages.map', 'gui.pages.photos', 'gui.pages.backups', 'gui.pages.advanced', 'gui.pages.mods', 'gui.pages.quests', 'gui.pages.welcome',
    ],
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
