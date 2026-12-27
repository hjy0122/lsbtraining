"""实验脚本共用的纯标准库图像小工具。

只使用 struct / zlib / pathlib，不依赖任何图像处理库，
与 src/bmp_io.py 的“红线”一致。
"""
from __future__ import annotations

import struct
import zlib
from pathlib import Path

from src.bmp_io import BMPImage


def rgb_rows(img: BMPImage) -> list[list[tuple[int, int, int]]]:
    """把 BMPImage 转成按视觉顺序（自上而下）排列的 (R, G, B) 行表。"""
    h = img.abs_height
    pal = img.palette
    rows = []
    for v in range(h):
        y = h - 1 - v if img.height > 0 else v
        base = y * img.row_size
        row = []
        if img.bit_count == 24:
            for x in range(img.width):
                o = base + 3 * x
                row.append((img.pixels[o + 2], img.pixels[o + 1], img.pixels[o]))
        else:
            for x in range(img.width):
                o = img.pixels[base + x] * 4
                row.append((pal[o + 2], pal[o + 1], pal[o]))
        rows.append(row)
    return rows


def write_bmp24(path, rows: list[list[tuple[int, int, int]]]) -> None:
    """把 (R, G, B) 行表写成不压缩的 24 位 BMP（自下而上，行末 4 字节对齐）。"""
    h, w = len(rows), len(rows[0])
    row_size = (w * 3 + 3) // 4 * 4
    pad = b"\x00" * (row_size - w * 3)
    body = bytearray()
    for row in reversed(rows):
        for r, g, b in row:
            body += bytes((b, g, r))
        body += pad
    file_header = struct.pack("<2sIHHI", b"BM", 54 + len(body), 0, 0, 54)
    info_header = struct.pack("<IiiHHIIiiII", 40, w, h, 1, 24, 0, len(body), 0, 0, 0, 0)
    Path(path).write_bytes(file_header + info_header + body)


def crop_same_format(img: BMPImage, drop: str) -> BMPImage:
    """删去一行像素并保持原位深。drop 为 "top" 或 "bottom"，指视觉方向。"""
    bottom_up = img.height > 0
    if (drop == "top") == bottom_up:
        pixels = img.pixels[: img.row_size * (img.abs_height - 1)]
    else:
        pixels = img.pixels[img.row_size:]
    height = img.height - 1 if bottom_up else img.height + 1
    info_header = bytearray(img.info_header)
    struct.pack_into("<i", info_header, 8, height)
    return BMPImage(
        width=img.width,
        height=height,
        bit_count=img.bit_count,
        row_size=img.row_size,
        off_bits=img.off_bits,
        palette=img.palette,
        pixels=bytearray(pixels),
        file_header=bytearray(img.file_header),
        info_header=info_header,
    )


def nearest_resize(rows, dst_w: int, dst_h: int):
    """最近邻重采样。"""
    src_h, src_w = len(rows), len(rows[0])
    return [
        [rows[int((y + 0.5) * src_h / dst_h)][int((x + 0.5) * src_w / dst_w)] for x in range(dst_w)]
        for y in range(dst_h)
    ]


def write_png(path, rows: list[list[tuple[int, int, int]]]) -> None:
    """把 (R, G, B) 行表写成 8 位真彩 PNG（无滤波，zlib 压缩）。"""
    h, w = len(rows), len(rows[0])
    raw = bytearray()
    for row in rows:
        raw.append(0)
        for r, g, b in row:
            raw += bytes((r, g, b))

    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    Path(path).write_bytes(png)


def save_side_by_side(path, panels: list[list[list[tuple[int, int, int]]]], gap: int = 12) -> None:
    """把若干行表从左到右拼在白底画布上并写成 PNG。"""
    heights = [len(p) for p in panels]
    widths = [len(p[0]) for p in panels]
    total_w = sum(widths) + gap * (len(panels) - 1)
    total_h = max(heights)
    canvas = [[(255, 255, 255)] * total_w for _ in range(total_h)]
    left = 0
    for p, pw, ph in zip(panels, widths, heights):
        for y in range(ph):
            canvas[total_h - ph + y][left:left + pw] = p[y]
        left += pw + gap
    write_png(path, canvas)
