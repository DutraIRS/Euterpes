"""Check all ELF files, including those inside Chaquopy's nested archives."""

import argparse
import io
import struct
import sys
import zipfile
from pathlib import Path

PAGE = 16384
ABIS = {"arm64-v8a": 183, "x86_64": 62}
REQUIRED = ("arm64-v8a",)
"""What every build has; x86_64, for the emulator, is checked only where it was built."""


def elf_loads(data):
    """Return the ELF machine and load segment alignment information."""
    if data[:4] != b"\x7fELF" or len(data) < 64 or data[4:6] != b"\x02\x01":
        raise ValueError("not a supported little-endian ELF64 file")
    machine = struct.unpack_from("<H", data, 18)[0]
    phoff = struct.unpack_from("<Q", data, 32)[0]
    phentsize, phnum = struct.unpack_from("<HH", data, 54)
    if phentsize < 56 or not phnum or phoff + phentsize * phnum > len(data):
        raise ValueError("invalid program-header table")
    loads = []
    for i in range(phnum):
        offset = phoff + i * phentsize
        kind, _, file_offset, vaddr, _, _, _, align = struct.unpack_from("<IIQQQQQQ", data, offset)
        if kind == 1:
            loads.append((align, file_offset, vaddr))
    if not loads:
        raise ValueError("no PT_LOAD segments")
    return machine, loads


def check_elf(data, full, name, seen, errors):
    """Validate a single ELF and record its ABI and filename."""
    abi = next((abi for abi in ABIS if abi in full), None)
    try:
        machine, loads = elf_loads(data)
        # A build of one ABI keeps its native modules in Chaquopy's common archive, whose path
        # names none: there the file's own machine says which it is.
        if abi is None and "requirements-common" in full:
            abi = next((known for known, number in ABIS.items() if number == machine), None)
        if abi is None:
            raise ValueError("unknown ABI")
        if machine != ABIS[abi]:
            raise ValueError(f"wrong ELF machine {machine}")
        for align, file_offset, vaddr in loads:
            if align < PAGE or align % PAGE or (vaddr - file_offset) % PAGE:
                raise ValueError(
                    f"PT_LOAD alignment={align:#x}, offset={file_offset:#x}, vaddr={vaddr:#x}"
                )
        seen[abi].add(name.rsplit("/", 1)[-1])
    except (ValueError, struct.error) as exc:
        errors.append(f"{full}: {exc}")


def check_archive(archive, label, seen, errors):
    """Check all ELFs in an APK or AAB and its nested ZIP archives."""
    with zipfile.ZipFile(archive) as z:
        for info in z.infolist():
            if info.is_dir():
                continue
            name = info.filename
            if name.endswith((".imy", ".zip")):
                check_archive(io.BytesIO(z.read(info)), f"{label}!{name}", seen, errors)
                continue
            data = z.read(info)
            if not data.startswith(b"\x7fELF"):
                if name.endswith(".so"):
                    errors.append(f"{label}!{name}: not an ELF file")
                continue
            full = f"{label}!{name}"
            check_elf(data, full, name, seen, errors)


def main():
    """Check an Android artifact and report failures."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="APK or AAB to inspect")
    args = parser.parse_args()
    seen = {abi: set() for abi in ABIS}
    errors = []
    try:
        check_archive(args.archive, str(args.archive), seen, errors)
    except (OSError, zipfile.BadZipFile) as exc:
        errors.append(str(exc))
    errors += missing(seen)
    for error in errors:
        print(error, file=sys.stderr)
    return bool(errors)


def missing(seen):
    """What an artifact lacks: arm64-v8a always; x86_64, an emulator's, only where it is built."""
    errors = []
    for abi, names in seen.items():
        print(f"{abi}: {len(names)} distinct aligned ELF names")
        if not names:
            if abi in REQUIRED:
                errors.append(f"{abi}: no aligned ELF files found")
            continue
        for required in ("lameenc.so", "libmp3lame.so"):
            if required not in names:
                errors.append(f"{abi}: missing aligned {required}")
    return errors


if __name__ == "__main__":
    sys.exit(main())
