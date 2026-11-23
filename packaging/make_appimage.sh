#!/usr/bin/env bash
# Build the Linux AppImage from the PyInstaller folder.
# Usage: packaging/make_appimage.sh
# Requires: a PyInstaller build on Linux (python -m PyInstaller packaging/euterpes.spec),
# and an appimagetool on the PATH or in ~/.local/bin.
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

# The desktop entry, the AppStream data and the icons, the same as the .deb's.
app_id="$(python -c 'import euterpes; print(euterpes.APP_ID)')"
ln -sf Euterpes "$stage/usr/bin/euterpes"  # the desktop entry runs "euterpes"
cp "packaging/$app_id.desktop" "$stage/"
install -Dm644 "packaging/$app_id.metainfo.xml" "$stage/usr/share/metainfo/$app_id.appdata.xml"
install -Dm644 euterpes/resources/icon-256.png "$stage/usr/share/icons/hicolor/256x256/apps/$app_id.png"
install -Dm644 website/assets/lyre.svg "$stage/usr/share/icons/hicolor/scalable/apps/$app_id.svg"
cp euterpes/resources/icon-256.png "$stage/$app_id.png"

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
