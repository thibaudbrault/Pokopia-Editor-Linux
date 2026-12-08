#!/usr/bin/env bash
# Build PokopiaEditor-x86_64.AppImage from the repository root.
#   bash packaging/linux/build-appimage.sh
# Needs: python3 (3.10+), python3-venv, curl. Output: dist/PokopiaEditor-x86_64.AppImage
set -euo pipefail
cd "$(dirname "$0")/../.."
ROOT=$PWD
BUILD=$ROOT/build/appimage
APPDIR=$BUILD/AppDir
mkdir -p "$BUILD" dist

# Isolated Python environment with the build dependencies
if [ ! -x "$BUILD/venv/bin/python" ]; then
    python3 -m venv "$BUILD/venv"
fi
PY=$BUILD/venv/bin/python
"$PY" -m pip install -q --upgrade pip
"$PY" -m pip install -q PySide6-Essentials pillow pyinstaller

# Folder build (starts faster than a one-file build inside an AppImage)
"$PY" -m PyInstaller packaging/linux/PokopiaEditor-appimage.spec --noconfirm \
    --distpath "$BUILD/dist" --workpath "$BUILD/work"

# AppDir layout
rm -rf "$APPDIR"
mkdir -p "$APPDIR/usr/lib" "$APPDIR/usr/share/applications" "$APPDIR/usr/share/icons/hicolor/256x256/apps"
cp -a "$BUILD/dist/PokopiaEditor" "$APPDIR/usr/lib/PokopiaEditor"
cp packaging/linux/AppRun "$APPDIR/AppRun"
chmod +x "$APPDIR/AppRun"
cp packaging/linux/pokopia-editor.desktop "$APPDIR/"
cp packaging/linux/pokopia-editor.desktop "$APPDIR/usr/share/applications/"
"$PY" - <<'PYEOF'
from PIL import Image
im = Image.open('data/app.png').convert('RGBA')
im.thumbnail((256, 256))
canvas = Image.new('RGBA', (256, 256))
canvas.paste(im, ((256 - im.width) // 2, (256 - im.height) // 2))
canvas.save('build/appimage/AppDir/pokopia-editor.png')
canvas.save('build/appimage/AppDir/usr/share/icons/hicolor/256x256/apps/pokopia-editor.png')
PYEOF
ln -sf pokopia-editor.png "$APPDIR/.DirIcon"

# libxcb-cursor is missing on many distributions and Qt 6.5+ needs it for X11
for lib in libxcb-cursor.so.0; do
    path=$(/sbin/ldconfig -p 2>/dev/null | awk -v l="$lib" '$1 == l && /x86-64/ {print $NF; exit}')
    if [ -n "${path:-}" ]; then
        cp -L "$path" "$APPDIR/usr/lib/"
    else
        echo "Note: $lib not found on this system, it will not be bundled."
    fi
done

# appimagetool
TOOL=$BUILD/appimagetool-x86_64.AppImage
if [ ! -x "$TOOL" ]; then
    curl -fL -o "$TOOL" https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage
    chmod +x "$TOOL"
fi
VERSION=$("$PY" -c "import version; print(version.VERSION_STR)" 2>/dev/null || echo dev)
export ARCH=x86_64 VERSION
APPIMAGE_EXTRACT_AND_RUN=1 "$TOOL" --no-appstream "$APPDIR" dist/PokopiaEditor-x86_64.AppImage
echo "Built dist/PokopiaEditor-x86_64.AppImage ($VERSION)"
