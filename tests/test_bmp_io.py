#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B-1/B-3：BMP 读写边界测试。

覆盖：8/24 位读取、非 BMP/截断/位深/压缩/调色板异常、非 4 倍数宽度、
保存后重读一致、头部字段不一致拒绝保存。

运行：python tests/test_bmp_io.py
"""

from __future__ import annotations

import struct
import sys
import tempfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src.bmp_io import read_bmp, save_bmp, BMPError  # noqa: E402

ORIGINALS = PROJECT_ROOT / "images" / "originals"
GRAY4X4 = ORIGINALS / "gray8" / "gray_4x4.bmp"
TRUE1 = ORIGINALS / "color24" / "color_test1.bmp"

_passed = 0
_failed = 0


def check(name: str, fn) -> None:
    global _passed, _failed
    try:
        fn()
        print(f"[通过] {name}")
        _passed += 1
    except Exception as exc:  # noqa: BLE001
        print(f"[失败] {name}：{exc}")
        _failed += 1


def tmp(name: str, data: bytes = b"") -> Path:
    path = Path(tempfile.gettempdir()) / name
    path.write_bytes(data)
    return path


def expect_error(path: Path, fragment: str) -> None:
    try:
        read_bmp(path)
    except BMPError as exc:
        if fragment not in str(exc):
            raise AssertionError(f'错误信息不含 "{fragment}"：{exc}') from exc
        return
    raise AssertionError("应当抛出 BMPError，但读取成功")


def patch_source(offset: int, fmt: str, value: int, tag: str) -> Path:
    data = bytearray(GRAY4X4.read_bytes())
    struct.pack_into(fmt, data, offset, value)
    return tmp(f"b1_{tag}.bmp", bytes(data))


def make_odd_width_bmp() -> bytes:
    """人工构造 3×2 8bpp BMP：每行 1 字节像素 + 3 字节填充。"""
    w, h = 3, 2
    row = ((w * 8 + 31) // 32) * 4
    assert row == 4
    pixels = bytearray()
    for y in range(h):
        for x in range(w):
            pixels.append((x * 13 + y * 7) % 256)
        pixels.extend(b"\x00" * (row - w))
    palette = b"".join(bytes((i, i, i, 0)) for i in range(256))
    off = 14 + 40 + len(palette)
    fh = struct.pack("<2sIHHI", b"BM", off + row * h, 0, 0, off)
    ih = struct.pack("<IiiHHIIiiII", 40, w, h, 1, 8, 0, row * h, 0, 0, 256, 256)
    return fh + ih + palette + bytes(pixels)


def t_gray_read() -> None:
    img = read_bmp(GRAY4X4)
    assert (img.width, img.height, img.bit_count) == (4, 4, 8)
    assert img.row_size == 4 and img.off_bits == 1078
    assert len(img.palette) == 1024 and len(img.pixels) == 16
    assert img.abs_height == 4 and img.usable_channels == 16
    assert img.kind == "256色灰度" and img.channels_per_pixel == 1


def t_color_read() -> None:
    img = read_bmp(TRUE1)
    assert img.bit_count == 24 and len(img.palette) == 0
    assert img.row_size == ((img.width * 24 + 31) // 32) * 4
    assert len(img.pixels) == img.row_size * img.abs_height
    assert img.kind == "24位真彩" and img.channels_per_pixel == 3
    assert img.usable_channels == img.width * img.abs_height * 3


def t_not_bmp() -> None:
    expect_error(tmp("b1_not_bmp.bin", b"this is not a bmp file"), "BM")


def t_missing_file() -> None:
    expect_error(Path(tempfile.gettempdir()) / "b1_no_such_file.bmp", "无法读取文件")


def t_truncated_header() -> None:
    expect_error(tmp("b1_header.bmp", GRAY4X4.read_bytes()[:30]), "文件长度不足")


def t_truncated_info() -> None:
    data = bytearray(GRAY4X4.read_bytes()[:100])
    struct.pack_into("<I", data, 14, 200)  # biSize 声明 200 字节，文件仅 100 字节
    expect_error(tmp("b1_info.bmp", bytes(data)), "信息头被截断")


def t_unsupported_bitcount() -> None:
    expect_error(patch_source(28, "<H", 4, "bitcount"), "8/24 位")


def t_compression() -> None:
    expect_error(patch_source(30, "<I", 1, "compress"), "不压缩")


def t_bad_palette() -> None:
    expect_error(patch_source(46, "<I", 16, "palette"), "调色板")


def t_bad_planes() -> None:
    expect_error(patch_source(26, "<H", 2, "planes"), "biPlanes")


def t_truncated_pixels() -> None:
    expect_error(tmp("b1_pixels.bmp", GRAY4X4.read_bytes()[:1079]), "像素数据长度不符")


def t_odd_width() -> None:
    src = tmp("b1_3x2.bmp", make_odd_width_bmp())
    img = read_bmp(src)
    assert img.width == 3 and img.row_size == 4 and len(img.pixels) == 8
    assert img.pixels[3] == 0 and img.pixels[7] == 0, "行填充保留但不算像素"
    out = tmp("b1_3x2_saved.bmp")
    save_bmp(img, out)
    again = read_bmp(out)
    assert bytes(again.pixels) == bytes(img.pixels)
    assert struct.unpack_from("<I", out.read_bytes(), 2)[0] == img.off_bits + 8


def t_save_roundtrip_gray() -> None:
    img = read_bmp(GRAY4X4)
    out = tmp("b1_gray_saved.bmp")
    save_bmp(img, out)
    again = read_bmp(out)
    assert bytes(again.pixels) == bytes(img.pixels)
    assert (again.width, again.height, again.bit_count) == (img.width, img.height, img.bit_count)


def t_save_roundtrip_color() -> None:
    img = read_bmp(TRUE1)
    out = tmp("b1_color_saved.bmp")
    save_bmp(img, out)
    again = read_bmp(out)
    assert bytes(again.pixels) == bytes(img.pixels)
    assert again.usable_channels == img.usable_channels


def t_save_field_mismatch() -> None:
    img = read_bmp(GRAY4X4)
    img.width += 1
    try:
        save_bmp(img, tmp("b1_mismatch.bmp"))
    except BMPError:
        return
    raise AssertionError("头部字段不一致时应拒绝保存")


if __name__ == "__main__":
    for name, fn in [
        ("8bpp 正常读取与属性", t_gray_read),
        ("24bpp 正常读取与属性", t_color_read),
        ("非 BMP 文件被拒绝", t_not_bmp),
        ("文件不存在被拒绝", t_missing_file),
        ("截断文件头被拒绝", t_truncated_header),
        ("信息头声明过长被拒绝", t_truncated_info),
        ("不支持位深被拒绝", t_unsupported_bitcount),
        ("压缩 BMP 被拒绝", t_compression),
        ("调色板长度异常被拒绝", t_bad_palette),
        ("biPlanes 非法被拒绝", t_bad_planes),
        ("像素区截断被拒绝", t_truncated_pixels),
        ("非 4 倍数宽度构造图读写", t_odd_width),
        ("8bpp 保存重读一致", t_save_roundtrip_gray),
        ("24bpp 保存重读一致", t_save_roundtrip_color),
        ("保存字段不一致被拒绝", t_save_field_mismatch),
    ]:
        check(name, fn)
    print("-" * 60)
    print(f"合计：{_passed} 通过 / {_failed} 失败")
    sys.exit(1 if _failed else 0)
