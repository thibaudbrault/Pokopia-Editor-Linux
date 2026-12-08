# PyInstaller folder build used by build-appimage.sh (paths are relative to this file).
import os
ROOT = os.path.abspath(os.path.join(SPECPATH, '..', '..'))
a = Analysis(
    [os.path.join(ROOT, 'pokopia_gui.py')],
    pathex=[ROOT],
    datas=[(os.path.join(ROOT, 'data'), 'data'), (os.path.join(ROOT, 'mods'), 'mods'),
           (os.path.join(ROOT, 'LICENSE'), '.')],
    hiddenimports=[
        'gui.pages.overview', 'gui.pages.bag', 'gui.pages.residents', 'gui.pages.moves',
        'gui.pages.wardrobe', 'gui.pages.collection', 'gui.pages.map', 'gui.pages.photos', 'gui.pages.backups', 'gui.pages.advanced', 'gui.pages.mods', 'gui.pages.quests', 'gui.pages.welcome',
    ],
    excludes=['tkinter', 'unittest', 'pydoc', 'test'],
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='PokopiaEditor', console=False, upx=False, strip=False)
coll = COLLECT(exe, a.binaries, a.datas, name='PokopiaEditor', upx=False, strip=False)
