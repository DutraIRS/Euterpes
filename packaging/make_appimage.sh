#!/usr/bin/env bash
# Build the Linux AppImage from the PyInstaller folder.
# Usage: packaging/make_appimage.sh [--appimagetool PATH]
# Requires: a PyInstaller build on Linux (python -m PyInstaller packaging/euterpes.spec),
# an appimagetool on the PATH or given by --appimagetool, and linuxdeploy if icons are missing.
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
cd "$root"

version="$(python -c 'import euterpes; print(euterpes.__version__)')"
stage="dist/appimage-staging/Euterpes.AppDir"
mkdir -p "$stage/usr/bin" dist

[ -d dist/Euterpes ] || { echo "dist/Euterpes is missing; run PyInstaller on Linux first" >&2; exit 1; }

# The program into the AppDir, under usr/bin as the layout wants.
cp -r dist/Euterpes/. "$stage/usr/bin/"
chmod +x "$stage/usr/bin/Euterpes" "$stage/usr/bin/euterpes-cli" 2>/dev/null || true

# The desktop entry and the icons. make_icon.py has no size flag; the 256 pixel
# icon is the source, scaled down here.
cat > "$stage/Euterpes.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=Euterpes
GenericName=Score writer
Comment=A score writer that plays, listens and teaches
Exec=Euterpes
Icon=euterpes
Categories=Audio;Music;Education;AudioVideo;
Terminal=false
StartupWMClass=Euterpes
DESKTOP

mkdir -p "$stage/usr/share/icons/hicolor"
python - <<PYICON
from pathlib import Path
from PySide6.QtGui import QImage

source = Path("euterpes/resources/icon-256.png")
base = QImage(str(source))
assert not base.isNull(), "icon-256.png is unreadable"
root = Path("$stage/usr/share/icons/hicolor")
for size in (16, 24, 32, 48, 64, 128, 256):
    target = root / f"{size}x{size}" / "apps" / "euterpes.png"
    target.parent.mkdir(parents=True, exist_ok=True)
    scaled = base.scaled(size, size)
    assert scaled.save(str(target), "PNG")
PYICON

# The AppRun wrapper: PyInstaller's binary already relocates itself.
cat > "$stage/AppRun" <<'WRAPPER'
#!/bin/bash
here="$(cd "$(dirname "$0")" && pwd)"
exec "$here/usr/bin/Euterpes" "$@"
WRAPPER
chmod +x "$stage/AppRun"

# Pack it. AppImages must not be built from a path with spaces; the dist folder is ours.
tool="appimagetool"
for candidate in "$HOME/.local/bin/appimagetool" /usr/local/bin/appimagetool /usr/bin/appimagetool; do
    [ -x "$candidate" ] && tool="$candidate" && break
done
"$tool" --comp zstd --no-appstream "$stage" "dist/Euterpes-$version-x86_64.AppImage"
echo "AppImage: dist/Euterpes-$version-x86_64.AppImage"
