"""Validate the final on-disk CodeDirectory, independently of the build helpers."""
import hashlib
from pathlib import Path
import runpy
import struct
import unittest


def checked_pages(data):
    offset = 32
    for _ in range(struct.unpack_from("<I", data, 16)[0]):
        command, size = struct.unpack_from("<II", data, offset)
        if command == 0x1D:
            start, length = struct.unpack_from("<II", data, offset + 8)
            break
        offset += size
    else:
        raise ValueError("Missing LC_CODE_SIGNATURE")
    magic, total, count, kind, location = struct.unpack_from(">5I", data, start)
    if (magic, total, count, kind) != (0xFADE0CC0, length, 1, 0) or start + length != len(data):
        raise ValueError("Invalid signature bounds")
    cd = data[start + location:]
    magic, length, _, _, first, _, _, pages, limit = struct.unpack_from(">9I", cd)
    hash_size, algorithm, _, shift = struct.unpack_from("4B", cd, 36)
    if (magic, length, hash_size, algorithm, shift) != (0xFADE0C02, len(cd), 32, 2, 12):
        raise ValueError("Unexpected CodeDirectory format")
    block = 1 << shift
    if limit != start or pages != (limit + block - 1) // block or first + pages * hash_size > length:
        raise ValueError("CodeDirectory does not cover all signed bytes")
    for i in range(pages):
        page = data[i * block:min(limit, (i + 1) * block)]
        expected = cd[first + i * hash_size:first + (i + 1) * hash_size]
        if hashlib.sha256(page).digest() != expected:
            raise ValueError(f"Invalid code page {i}")
    return pages


class TrampolineSignature(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = runpy.run_path(str(Path(__file__).with_name("mk_tramp_dylib.py")))["build"]()

    def test_final_image(self):
        self.assertEqual(checked_pages(self.data), 13)

    def test_modified_header_and_last_partial_page(self):
        for offset in (24, 0xC000):
            with self.subTest(offset=offset):
                changed = bytearray(self.data)
                changed[offset] ^= 1
                with self.assertRaisesRegex(ValueError, f"Invalid code page {offset // 4096}$"):
                    checked_pages(changed)


if __name__ == "__main__":
    unittest.main()
