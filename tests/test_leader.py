"""Run with python tests/test_leader.py."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.bmp_io import read_bmp
from src.stego import embed_text, iter_usable_indices
from src.keyed_stego import (
    embed_keyed, extract_keyed, keyed_capacity_bytes, iter_keyed_indices,
    _iter_positions, _seed_from_key,
)


class LeaderTests(unittest.TestCase):
    def setUp(self):
        self.img = read_bmp(ROOT / "images/originals/color24/color_test2.bmp")

    def test_padding(self):
        img = self.img
        for depth in (8, 24):
            img.bit_count = depth
            img.width = 3
            img.row_size = 4 if depth == 8 else 12
            img.height = -64
            img.pixels = bytearray([170] * (64 * img.row_size))
            usable = list(iter_usable_indices(img))
            expected = [usable[i] for i in _iter_positions(_seed_from_key("A"), 3, len(usable))]
            self.assertEqual(list(iter_keyed_indices(img, "A", 3)), expected)
            embed_keyed(img, "中文", "A", 3)
            self.assertEqual(extract_keyed(img, "A", 3), "中文")
            for i in set(range(len(img.pixels))) - set(usable):
                self.assertEqual(img.pixels[i], 170)

    def test_full(self):
        for gap in (16, 64, 256):
            n = keyed_capacity_bytes(self.img, "A", gap)
            embed_keyed(self.img, "a"*n, "A", gap)
            before = bytes(self.img.pixels)
            with self.assertRaises(ValueError):
                embed_keyed(self.img, "a"*(n+1), "A", gap)
            self.assertEqual(before, self.img.pixels)
            self.assertEqual(extract_keyed(self.img, "A", gap), "a"*n)

    def test_short_header(self):
        self.img.file_header = bytearray(6)
        before = bytes(self.img.pixels)
        for func, args in [(embed_text, ()), (embed_keyed, ("A",))]:
            with self.assertRaises(ValueError):
                func(self.img, "abc", *args)
            self.assertEqual(before, self.img.pixels)


if __name__ == "__main__":
    unittest.main()
