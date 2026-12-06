"""Fetch the Android wheels the camera scan and LaTeX blocks need, pinned by hash, beside LAME's.

homr reads a page with numpy and Pillow, which Chaquopy's package index has built for Android
and Python 3.13, with the libraries they link (OpenBLAS, its Fortran runtime and the C++
runtime; FreeType, libjpeg and libpng).
Chaquopy installs only from ``android/build/lame-wheels`` (``--no-index``), so they are put
there, each checked against its SHA-256 and, for arm64-v8a, for 16 KB ELF alignment. The
x86_64 builds of OpenBLAS and its Fortran runtime are 4 KB aligned, so x86_64 is built only for
the emulator (``euterpes.x86=true`` in ``android/local.properties``), never for release. Run it
once before the first build: ``python android/fetch_wheels.py``.
"""

import hashlib
import io
import sys
import urllib.request
import zipfile
from pathlib import Path

import verify_16k

INDEX = "https://chaquo.com/pypi-13.1"
WHEELS = {
    "numpy-1.26.2-0-cp313-cp313-android_24_arm64_v8a.whl": (
        "05db9adc14aa49f075a5ea5c59559c361e54efd926f321eddd3b37e2fd05b721"
    ),
    "numpy-1.26.2-0-cp313-cp313-android_24_x86_64.whl": (
        "5b24863b756d2a0adc0405a7c1a74f9acfd7c3aa66b920c8760daafc12a26da7"
    ),
    "chaquopy_openblas-0.2.20-5-py3-none-android_21_arm64_v8a.whl": (
        "1e8e67a4f9e2fcde384890678bafbf7ffefe7b2cb4887e5c2996ba7607f4324c"
    ),
    "chaquopy_openblas-0.2.20-5-py3-none-android_21_x86_64.whl": (
        "6b258351c0ce1229f71057808f51117ab96c291d3ef1887a92e1d5fb75d319be"
    ),
    "chaquopy_libgfortran-4.9-0-py3-none-android_21_arm64_v8a.whl": (
        "0b4caed1147f2a19707d4ba730afea57f7b8f2d8c046d8a48cf49377741c4604"
    ),
    "chaquopy_libgfortran-4.9-0-py3-none-android_21_x86_64.whl": (
        "375b3f8949f1826a969586fa529178f469f5e86565896be201264cf7faa35ee8"
    ),
    "chaquopy_libcxx-180000-0-py3-none-android_24_arm64_v8a.whl": (
        "811547210b01eefb0fb850fd35bd27b53a00a76b9466b8c03e049b7e8175004b"
    ),
    "chaquopy_libcxx-180000-0-py3-none-android_24_x86_64.whl": (
        "dd56e48a66d08e352a1aacb6e3e9ff50788ae1b140b30bbd33d8bbb6854390c4"
    ),
    "pillow-11.0.0-0-cp313-cp313-android_24_arm64_v8a.whl": (
        "0d380685ae11d55ab6ac8152b1eb79999913c458f412fa50d7cc9157558bd174"
    ),
    "pillow-11.0.0-0-cp313-cp313-android_24_x86_64.whl": (
        "5a9a22a405d55126efa6dad46d700e118ec2ff177d9a793050336d54fc0ed55b"
    ),
    # Build 1, not 2: build 2's arm64 library is not 16 KB aligned.
    "chaquopy_freetype-2.9.1-1-py3-none-android_21_arm64_v8a.whl": (
        "c2261797b0162e4015f1f26d6a667df890c07e86ea0ddfc93c852cc0d54dda2f"
    ),
    "chaquopy_freetype-2.9.1-1-py3-none-android_21_x86_64.whl": (
        "b8a725d52ab5328047063cc7ec8649490486ab22dd232d8402a46723e75b4dd2"
    ),
    "chaquopy_libjpeg-1.5.3-1-py3-none-android_21_arm64_v8a.whl": (
        "5555be57a2633fb5a3c0c810e89c8b705c471e3dabd95aa596fc7fdd48322728"
    ),
    "chaquopy_libjpeg-1.5.3-1-py3-none-android_21_x86_64.whl": (
        "0ae61fe258eb17a34e66fb6b1c233eb6c5e6a8854e0900a1806422e9f5625a86"
    ),
    "chaquopy_libpng-1.6.34-1-py3-none-android_21_arm64_v8a.whl": (
        "e85448712d56821f5f4aa6909d1a79d2323e6c2038032fe4581dad3739afb551"
    ),
    "chaquopy_libpng-1.6.34-1-py3-none-android_21_x86_64.whl": (
        "c5f67379746ccd2094f241f1a3565fac345f357c9190b9b375ea71bffca39d79"
    ),
}
# Plain-Python wheels from PyPI, at their full address: latex2mathml writes a LaTeX block's
# formulas as MathML, for the phone's web view to draw.
PYPI = {
    "latex2mathml-3.81.1-py3-none-any.whl": (
        "https://files.pythonhosted.org/packages/07/30/"
        "b8bcfb01a2514cb7554a048ed52883de276e66d757c3cc535a3c29eb9e98/",
        "c337668441b71c819b6733905a8058ba9a9d767bae11a0c5fdacb3aff31361bd",
    ),
}
FOLDER = Path(__file__).resolve().parent / "build" / "lame-wheels"


def aligned(data: bytes) -> bool:
    """Whether every library in a wheel loads on 16 KB pages."""
    page = verify_16k.PAGE
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        for name in archive.namelist():
            body = archive.read(name)
            if body.startswith(b"\x7fELF"):
                _machine, loads = verify_16k.elf_loads(body)
                if any(a < page or a % page or (v - o) % page for a, o, v in loads):
                    return False
    return True


def main() -> int:
    """Fetch the wheels not yet there; nonzero if one is wrong."""
    FOLDER.mkdir(parents=True, exist_ok=True)
    wanted = {
        name: (f"{INDEX}/{name.split('-', 1)[0].replace('_', '-')}/{name}", digest)
        for name, digest in WHEELS.items()
    }
    wanted.update({name: (folder + name, digest) for name, (folder, digest) in PYPI.items()})
    for name, (address, digest) in wanted.items():
        target = FOLDER / name
        if target.is_file() and hashlib.sha256(target.read_bytes()).hexdigest() == digest:
            continue
        with urllib.request.urlopen(address, timeout=300) as response:
            data = response.read()
        if hashlib.sha256(data).hexdigest() != digest:
            print(f"{name}: wrong SHA-256", file=sys.stderr)
            return 1
        if "arm64" in name and not aligned(data):
            print(f"{name}: not 16 KB aligned", file=sys.stderr)
            return 1
        target.write_bytes(data)
        print(f"fetched {name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
