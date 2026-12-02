"""Rebuild Chaquopy's LAME dependency with 16 KB ELF alignment."""

import argparse
import base64
import csv
import hashlib
import io
import os
import re
import shutil
import subprocess
import sys
import tarfile
import urllib.request
import zipfile
from pathlib import Path

import verify_16k

ROOT = Path(__file__).resolve().parent
WORK = ROOT / "build" / "lame-16k"
OUTPUT = ROOT / "build" / "lame-wheels"
SOURCE = "lame-3.100.tar.gz"
SOURCE_URL = "https://downloads.sourceforge.net/project/lame/lame/3.100/" + SOURCE
SOURCE_HASH = "ddfe36cab873794038ae2c1210557ad34857a4b6bdc515785d1da9e175b1da1e"
WHEELS = {
    "chaquopy_lame-3.100-0-py3-none-android_21_arm64_v8a.whl": (
        "chaquopy-lame",
        "040884fc98d2404886178d632894bb7374cdd31d0eb68476c4ff2a7835aa4fef",
    ),
    "chaquopy_lame-3.100-0-py3-none-android_21_x86_64.whl": (
        "chaquopy-lame",
        "a071715e2acadaebda38f94cbc54bb394a38e88716f699e6f4d50b293e54c412",
    ),
    "lameenc-1.7.0-0-cp313-cp313-android_24_arm64_v8a.whl": (
        "lameenc",
        "c0c777889af540e84b519e362febdb8bb6b4de080557524093d9e693dd4de43a",
    ),
    "lameenc-1.7.0-0-cp313-cp313-android_24_x86_64.whl": (
        "lameenc",
        "74c9388bb18528b12d04b7409f71923f4d9d67efdb41f3e63a570a8244301513",
    ),
}


def download(url, digest, path):
    """Fetch a pinned input, rejecting modified or incomplete downloads."""
    data = path.read_bytes() if path.exists() else urllib.request.urlopen(url, timeout=120).read()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"SHA-256 mismatch: {path.name}")
    path.write_bytes(data)


def posix_path(bash, path):
    """Convert Windows paths for Git Bash; leave Unix paths unchanged."""
    if os.name != "nt":
        return str(path)
    return subprocess.check_output(
        [bash, "-c", 'cygpath -u "$1"', "path", str(path)], text=True
    ).strip()


def short_path(path):
    """Return a Windows short path so libtool can invoke a shell without spaces."""
    if os.name != "nt":
        return str(path)
    import ctypes

    buffer = ctypes.create_unicode_buffer(32768)
    if not ctypes.windll.kernel32.GetShortPathNameW(str(path), buffer, len(buffer)):
        raise OSError(f"Cannot get short path for {path}")
    return buffer.value.replace("\\", "/")


def compile_lame(abi, target, toolchain, bash, make, shell):
    """Configure and compile one ABI using the NDK LLVM toolchain."""
    build = WORK / f"build-{abi}"
    build.mkdir(parents=True, exist_ok=True)
    compiler = posix_path(bash, toolchain / "bin" / ("clang.exe" if os.name == "nt" else "clang"))
    env = os.environ.copy()
    if os.name == "nt":
        env["PATH"] = os.pathsep.join(
            (str(Path(shell).parent), str(Path(make).parent), env["PATH"])
        )
    env.update(
        CC=f"{compiler} --target={target}26",
        AR=posix_path(bash, toolchain / "bin" / ("llvm-ar.exe" if os.name == "nt" else "llvm-ar")),
        RANLIB=posix_path(
            bash, toolchain / "bin" / ("llvm-ranlib.exe" if os.name == "nt" else "llvm-ranlib")
        ),
        CFLAGS="-O2 -fPIC",
        LDFLAGS="-Wl,-z,max-page-size=16384,--undefined-version",
    )
    subprocess.run(
        [
            bash,
            "../lame-3.100/configure",
            f"--host={target}",
            "--disable-frontend",
            "--disable-decoder",
            "--disable-static",
            "--disable-nasm",
        ],
        cwd=build,
        env=env,
        check=True,
    )
    subprocess.run(
        [make, "-j4", f"MAKE={short_path(make)}", f"SHELL={short_path(shell)}"],
        cwd=build,
        env=env,
        check=True,
    )
    return build / "libmp3lame" / ".libs" / "libmp3lame.so"


def repack_wheel(source, library, destination):
    """Replace the old shared library, remove the unused executable, and rewrite RECORD."""
    record_name = "chaquopy_lame-3.100.dist-info/RECORD"
    entries = {}
    with zipfile.ZipFile(source) as wheel:
        for name in wheel.namelist():
            if name in (record_name, "chaquopy/bin/lame", "chaquopy/lib/libmp3lame.la"):
                continue
            data = wheel.read(name)
            if name == "chaquopy/lib/libmp3lame.so":
                data = library
            elif name == "chaquopy_lame-3.100.dist-info/WHEEL":
                data = data.replace(b"Build: 0\n", b"Build: 1\n")
            entries[name] = data
    if "chaquopy/lib/libmp3lame.so" not in entries:
        raise ValueError("LAME library missing from original wheel")
    record = io.StringIO(newline="")
    writer = csv.writer(record, lineterminator="\n")
    for name, data in entries.items():
        digest = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode()
        writer.writerow((name, f"sha256={digest}", len(data)))
    writer.writerow((record_name, "", ""))
    entries[record_name] = record.getvalue().encode()
    with zipfile.ZipFile(destination, "w", compression=zipfile.ZIP_DEFLATED) as wheel:
        for name, data in entries.items():
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o644 << 16
            wheel.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED)


def check_library(abi, toolchain, library, encoder_wheel):
    """Check alignment and that the encoder's LAME imports are exported."""
    data = library.read_bytes()
    machine, loads = verify_16k.elf_loads(data)
    if machine != verify_16k.ABIS[abi.replace("_v8a", "-v8a")]:
        raise ValueError(f"{abi}: incorrect ELF machine")
    if any(
        align < 16384 or align % 16384 or (vaddr - offset) % 16384 for align, offset, vaddr in loads
    ):
        raise ValueError(f"{abi}: LAME is not 16 KB aligned")
    with zipfile.ZipFile(encoder_wheel) as wheel:
        extension = WORK / f"lameenc-{abi}.so"
        extension.write_bytes(wheel.read("lameenc.so"))
    readelf = toolchain / "bin" / ("llvm-readelf.exe" if os.name == "nt" else "llvm-readelf")

    def symbols(path, kind):
        text = subprocess.check_output([readelf, "--dyn-syms", "--wide", path], text=True)
        return {
            match.group(2)
            for line in text.splitlines()
            if (match := re.search(r"\b(UND|\d+)\s+(lame_\w+)(?:@\S+)?$", line))
            and (match.group(1) == "UND") == (kind == "undefined")
        }

    needed = symbols(extension, "undefined")
    missing = needed - symbols(library, "defined")
    if not needed or missing:
        raise ValueError(f"{abi}: missing LAME encoder symbols: {sorted(missing)}")


def main():
    """Build the two locally indexed Android wheels."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ndk", required=True, type=Path, help="Android NDK r30 directory")
    parser.add_argument("--bash", default="bash", help="Bash executable (Git Bash on Windows)")
    parser.add_argument("--make", default="make", help="GNU make executable")
    parser.add_argument("--shell", default="sh", help="POSIX shell used by GNU make")
    args = parser.parse_args()
    bash = shutil.which(args.bash) or args.bash
    make = shutil.which(args.make) or args.make
    shell = shutil.which(args.shell) or args.shell
    host = (
        "windows-x86_64"
        if os.name == "nt"
        else "darwin-x86_64"
        if sys.platform == "darwin"
        else "linux-x86_64"
    )
    toolchain = args.ndk.resolve() / "toolchains" / "llvm" / "prebuilt" / host
    revision = (args.ndk / "source.properties").read_text()
    if not re.search(r"^Pkg\.Revision\s*=\s*30\.0\.16248370\s*$", revision, re.MULTILINE):
        raise ValueError("Android NDK r30 (30.0.16248370) is required")
    WORK.mkdir(parents=True, exist_ok=True)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    download(SOURCE_URL, SOURCE_HASH, WORK / SOURCE)
    with tarfile.open(WORK / SOURCE) as tar:
        tar.extractall(WORK, filter="data")
    for name, (project, digest) in WHEELS.items():
        download(f"https://chaquo.com/pypi-13.1/{project}/{name}", digest, WORK / name)
        if project == "lameenc":
            shutil.copyfile(WORK / name, OUTPUT / name)
    for abi, target in (("arm64_v8a", "aarch64-linux-android"), ("x86_64", "x86_64-linux-android")):
        library = compile_lame(abi, target, toolchain, bash, make, shell)
        encoder = WORK / f"lameenc-1.7.0-0-cp313-cp313-android_24_{abi}.whl"
        check_library(abi, toolchain, library, encoder)
        name = f"chaquopy_lame-3.100-0-py3-none-android_21_{abi}.whl"
        repack_wheel(WORK / name, library.read_bytes(), OUTPUT / name.replace("-0-", "-1-"))
    print(f"Built wheels in {OUTPUT}")


if __name__ == "__main__":
    main()
