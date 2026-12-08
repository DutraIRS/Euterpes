"""Tests for Android ELF alignment checks."""

import base64
import csv
import hashlib
import io
import struct
import unittest
import zipfile

import build_lame_wheels
import verify_16k


def elf(machine, alignment, offset=0, address=0):
    """Construct a minimal ELF64 with a single load segment."""
    data = bytearray(120)
    data[:6] = b"\x7fELF\x02\x01"
    struct.pack_into("<H", data, 18, machine)
    struct.pack_into("<Q", data, 32, 64)
    struct.pack_into("<HH", data, 54, 56, 1)
    struct.pack_into("<IIQQQQQQ", data, 64, 1, 0, offset, address, 0, 0, 0, alignment)
    return bytes(data)


def archive(entries):
    """Construct an archive in memory."""
    result = io.BytesIO()
    with zipfile.ZipFile(result, "w") as z:
        for name, data in entries.items():
            z.writestr(name, data)
    result.seek(0)
    return result


class Verify16kTest(unittest.TestCase):
    """Check nested archives and invalid native binaries."""

    def test_nested_libraries(self):
        """Find ELF files inside Chaquopy's archives."""
        nested = archive({"lameenc.so": elf(183, 0x4000)})
        outer = archive({"assets/requirements-arm64-v8a.imy": nested.getvalue()})
        seen = {abi: set() for abi in verify_16k.ABIS}
        errors = []
        verify_16k.check_archive(outer, "app.apk", seen, errors)
        self.assertEqual(errors, [])
        self.assertEqual(seen["arm64-v8a"], {"lameenc.so"})

    def test_common_archive_of_a_one_abi_build(self):
        """Its libraries count for the ABI of their machine, and are still checked."""
        nested = archive({"lameenc.so": elf(183, 0x4000), "bad.so": elf(183, 0x1000)})
        outer = archive({"assets/requirements-common.imy": nested.getvalue()})
        seen = {abi: set() for abi in verify_16k.ABIS}
        errors = []
        verify_16k.check_archive(outer, "app.apk", seen, errors)
        self.assertEqual(len(errors), 1)
        self.assertEqual(seen["arm64-v8a"], {"lameenc.so"})

    def test_bad_alignment_and_wrong_machine_are_rejected(self):
        """Reject insufficient alignment, ABI mismatches and incongruent segments."""
        outer = archive(
            {
                "lib/arm64-v8a/bad.so": elf(183, 0x1000),
                "lib/x86_64/wrong.so": elf(183, 0x4000),
                "lib/x86_64/congruence.so": elf(62, 0x4000, 1, 0),
            }
        )
        errors = []
        verify_16k.check_archive(outer, "app.apk", {abi: set() for abi in verify_16k.ABIS}, errors)
        self.assertEqual(len(errors), 3)

    def test_invalid_so_and_truncated_elf_are_rejected(self):
        """Reject malformed shared objects."""
        outer = archive({"lib/arm64-v8a/a.so": b"invalid", "lib/arm64-v8a/b.so": b"\x7fELF"})
        errors = []
        verify_16k.check_archive(outer, "app.apk", {abi: set() for abi in verify_16k.ABIS}, errors)
        self.assertEqual(len(errors), 2)

    def test_repacked_wheel_replaces_library_and_drops_executable(self):
        """The local wheel contains the rebuilt library and consistent metadata."""
        source = archive(
            {
                "chaquopy/bin/lame": b"old executable",
                "chaquopy/lib/libmp3lame.so": b"old",
                "chaquopy_lame-3.100.dist-info/WHEEL": b"Build: 0\n",
                "chaquopy_lame-3.100.dist-info/RECORD": b"old",
            }
        )
        output = io.BytesIO()
        build_lame_wheels.repack_wheel(source, b"aligned library", output)
        with zipfile.ZipFile(output) as wheel:
            self.assertNotIn("chaquopy/bin/lame", wheel.namelist())
            self.assertEqual(wheel.read("chaquopy/lib/libmp3lame.so"), b"aligned library")
            self.assertEqual(wheel.read("chaquopy_lame-3.100.dist-info/WHEEL"), b"Build: 1\n")
            record = wheel.read("chaquopy_lame-3.100.dist-info/RECORD").decode()
            rows = {row[0]: row[1:] for row in csv.reader(io.StringIO(record))}
            digest = base64.urlsafe_b64encode(hashlib.sha256(b"aligned library").digest())
            self.assertEqual(
                rows["chaquopy/lib/libmp3lame.so"],
                [f"sha256={digest.rstrip(b'=').decode()}", str(len(b"aligned library"))],
            )
            self.assertTrue(
                all(info.date_time == (1980, 1, 1, 0, 0, 0) for info in wheel.infolist())
            )
        second = io.BytesIO()
        build_lame_wheels.repack_wheel(source, b"aligned library", second)
        self.assertEqual(output.getvalue(), second.getvalue())


if __name__ == "__main__":
    unittest.main()
