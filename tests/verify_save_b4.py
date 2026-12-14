#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B-4：保存合法性验证（程序侧）。

生成两类载密 BMP 保存到 images/output/，验证：
1. save_bmp 重算 bfSize / biSizeImage 且字段自洽
2. 保存后重读，像素逐字节一致、长度头一致
3. 重新打开载密图能正确提取文本（中文无乱码）

Windows「画图」打开验证由人工完成，见 docs/B4_save_validation.md。

运行：python tests/verify_save_b4.py
"""

from __future__ import annotations

import struct
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src.bmp_io import read_bmp, save_bmp  # noqa: E402
from src.stego import embed_text, extract_text, read_length_from_header  # noqa: E402

ORIGINALS = PROJECT_ROOT / "images" / "originals"
OUTPUT = PROJECT_ROOT / "images" / "output"
OUTPUT.mkdir(parents=True, exist_ok=True)

CASES = [
    ("b4_gray_8bpp.bmp", ORIGINALS / "gray8" / "gray_4x4.bmp", "?S"),
    ("b4_color_24bpp.bmp", ORIGINALS / "color24" / "color_test1.bmp", "LSB隐藏测试-中文OK!"),
]


def header_fields(path: Path) -> tuple[int, int, int]:
    data = path.read_bytes()
    size = struct.unpack_from("<I", data, 2)[0]
    size_image = struct.unpack_from("<I", data, 34)[0]
    return size, size_image, len(data)


def run_case(out_name: str, src_path: Path, text: str) -> bool:
    img = read_bmp(src_path)
    original_pixels = bytes(img.pixels)
    embed_text(img, text)
    out = OUTPUT / out_name
    save_bmp(img, out)

    # 1. 头部字段自洽
    declared_size, declared_image, actual_size = header_fields(out)
    assert declared_size == actual_size, f"bfSize 不符：{declared_size} != {actual_size}"
    expected_image = img.row_size * img.abs_height
    assert declared_image == expected_image, f"biSizeImage 不符：{declared_image} != {expected_image}"

    # 2. 重读像素一致（载密后的像素，非原始）
    reopened = read_bmp(out)
    assert bytes(reopened.pixels) == bytes(img.pixels), "重读像素与保存前不一致"
    assert bytes(reopened.pixels) != original_pixels, "载密像素应与原图不同"

    # 3. 长度头与提取文本
    length = read_length_from_header(reopened)
    assert length == len(text.encode("utf-8")), f"长度头错误：{length}"
    extracted = extract_text(reopened)
    assert extracted == text, f"提取文本不一致：{extracted!r} != {text!r}"

    print(f"[通过] {out_name}: {img.bit_count}bpp {img.width}x{img.abs_height}, "
          f"bfSize={declared_size}, biSizeImage={declared_image}, "
          f"长度={length}B, 提取一致")
    return True


if __name__ == "__main__":
    ok = sum(run_case(*case) for case in CASES)
    print("-" * 60)
    print(f"B-4 程序侧验证：{ok}/{len(CASES)} 通过；样本在 images/output/")
    sys.exit(0 if ok == len(CASES) else 1)
