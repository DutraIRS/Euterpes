#!/usr/bin/env bash
# Builds Euterpes for Linux.
#
# Produces, in dist/:
#   Euterpes/                     the app folder (Euterpes and euterpes-cli)
#   Euterpes-Linux-x86_64.tar.gz  the same folder, a portable archive
#   Euterpes-Linux-amd64.deb      the .deb package (needs dpkg-deb)
#   SHA256SUMS-linux.txt          checksums of the downloads
#
# The names carry no version, so the website can link to /releases/latest/download/<name>;
# the version is inside the package. packaging/make_appimage.sh turns the same folder into an
# AppImage.
#
# Needs Python 3.12+ with requirements-dev.txt installed (python-rtmidi builds from source:
# install libasound2-dev first). The program bundles Python, Qt and the wheels; the .deb also
# Depends on the system libraries Qt talks to (X11, Wayland, GL), on PortAudio for sound and on
# ALSA for MIDI. Check the result with:  dpkg-deb -I dist/Euterpes-Linux-amd64.deb
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"

python="python3"
if [ -x ".venv/bin/python" ]; then python=".venv/bin/python"; fi
version="$("$python" -c 'import euterpes; print(euterpes.__version__)')"
app_id="$("$python" -c 'import euterpes; print(euterpes.APP_ID)')"
echo "Building Euterpes $version"

rm -rf dist build
"$python" -m PyInstaller --noconfirm --clean --distpath dist --workpath build/pyinstaller \
    packaging/euterpes.spec

# What reads printed music comes inside the program: nothing for the user to install.
"$python" tools/fetch_engines.py
cp -a engines dist/Euterpes/engines
for file in homr/LICENSE.txt homr/OCR-LICENSE.txt homr/SOURCE.txt 'homr/segnet_*.onnx' \
    'homr/encoder_*.onnx' 'homr/decoder_*.onnx' 'homr/staff_relations_*.onnx' \
    'homr/staff_pieces_*.onnx' 'homr/numbers_*.onnx' 'homr/PP-OCRv6_*.onnx' \
    'homr/ch_ppocr_*.onnx'; do
    compgen -G "dist/Euterpes/engines/$file" >/dev/null ||
        { echo "the package lacks engines/$file"; exit 1; }
done

# The packaged program must import every module and build its window (offscreen, nothing shown).
QT_QPA_PLATFORM=offscreen dist/Euterpes/Euterpes --self-test

tar -C dist -czf dist/Euterpes-Linux-x86_64.tar.gz Euterpes

# The .deb. A version such as 0.2.0-rc1 becomes 0.2.0~rc1 (Debian's pre-release order).
deb_version="${version%%-*}"
if [ "$deb_version" != "$version" ]; then deb_version="${deb_version}~${version#*-}"; fi
staging=build/deb
icons="$staging/usr/share/icons/hicolor"
install -d "$staging/DEBIAN" "$staging/usr/lib" "$staging/usr/bin" \
    "$staging/usr/share/applications" "$staging/usr/share/metainfo" \
    "$icons/256x256/apps" "$icons/512x512/apps" "$icons/scalable/apps" \
    "$staging/usr/share/doc/euterpes"
cp -r dist/Euterpes "$staging/usr/lib/Euterpes"

for tool in Euterpes:euterpes euterpes-cli:euterpes-cli; do
    cat > "$staging/usr/bin/${tool#*:}" <<WRAPPER
#!/bin/sh
exec /usr/lib/Euterpes/${tool%%:*} "\$@"
WRAPPER
    chmod 755 "$staging/usr/bin/${tool#*:}"
done

install -m 644 "packaging/$app_id.desktop" "$staging/usr/share/applications/"
install -m 644 "packaging/$app_id.metainfo.xml" "$staging/usr/share/metainfo/"
install -m 644 euterpes/resources/icon-256.png "$icons/256x256/apps/$app_id.png"
install -m 644 website/assets/icon-512.png "$icons/512x512/apps/$app_id.png"
install -m 644 website/assets/lyre.svg "$icons/scalable/apps/$app_id.svg"
install -m 644 packaging/debian-copyright "$staging/usr/share/doc/euterpes/copyright"
gzip -9n < CHANGELOG.md > "$staging/usr/share/doc/euterpes/changelog.gz"

# Debian permissions whatever the build umask: folders 755, files 644, programs 755
# (shared libraries are not programs).
find "$staging/usr" -type d -exec chmod 755 {} +
find "$staging/usr" -type f -exec chmod u+rw,go+r,go-w {} +
find "$staging/usr" -type f -name "*.so*" -exec chmod 644 {} +

# The newest glibc symbol any bundled binary needs is the oldest distribution it runs on.
glibc="$(find dist/Euterpes -type f \( -name '*.so*' -o -perm -u+x \) -exec objdump -T {} + \
    2>/dev/null | grep -oE 'GLIBC_[0-9]+\.[0-9]+' | sed 's/GLIBC_//' | sort -uV | tail -1 || true)"
echo "Needs glibc ${glibc:-2.31} or newer"

cat > "$staging/DEBIAN/control" <<CONTROL
Package: euterpes
Version: $deb_version
Architecture: amd64
Maintainer: Iago Riveiro Santos Dutra <iagorivsd@gmail.com>
Installed-Size: $(du -sk --exclude=DEBIAN "$staging/usr" | cut -f1)
Depends: libc6 (>= ${glibc:-2.31}), libportaudio2, libasound2t64 | libasound2, libdbus-1-3, libegl1, libfontconfig1, libgl1, libwayland-client0, libx11-6, libxkbcommon0, libxkbcommon-x11-0, libxcb-cursor0, libxcb-icccm4, libxcb-keysyms1, libxcb-shape0, libxcb-xinerama0, libxcb-xkb1, desktop-file-utils, shared-mime-info, libfreetype6
Recommends: lilypond
Suggests: fluid-soundfont-gm
Section: sound
Priority: optional
Homepage: https://dutrairs.github.io/Euterpes/
Description: Score editor that plays, listens and helps you practice
 Euterpes writes scores as plain LilyPond text: edit the text, or click and
 drag on the staff, and both change the same text. It plays scores with a
 built-in synthesiser or your own SoundFont, has a metronome and a tuner,
 lets you practice your part on a MIDI keyboard or the microphone, and
 exports PDF, MusicXML, MIDI, WAV and MP3. LilyPond, when installed, engraves
 print-quality PDF.
CONTROL

cat > "$staging/DEBIAN/postinst" <<'POSTINST'
#!/bin/sh
set -e
if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database -q /usr/share/applications || true
fi
exit 0
POSTINST
chmod 755 "$staging/DEBIAN/postinst"

dpkg-deb --build --root-owner-group "$staging" dist/Euterpes-Linux-amd64.deb

sha256sum dist/Euterpes-Linux-x86_64.tar.gz dist/Euterpes-Linux-amd64.deb \
    | sed "s#  dist/#  #" > dist/SHA256SUMS-linux.txt

echo "Done: $root/dist"
ls -lh dist
