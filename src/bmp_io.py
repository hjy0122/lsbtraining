#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""BMP 读取与保存（负责人：成员 B）。

红线：只使用 Python 标准库，禁止 import PIL / OpenCV / numpy 等图像处理库。
本文件是组长准备的可运行参考实现，成员 B 的任务：
1. 对照讲义与十六进制工具审查字段偏移；
2. 补充 8bpp 调色板合法性、异常文件、非 4 倍数宽度等边界校验；
3. 为 read_bmp / save_bmp 编写测试；
4. 在报告中写明数据结构设计。
"""

from __future__ import annotations

import struct
from dataclasses import dataclass
from pathlib import Path

FILE_HEADER_SIZE = 14
INFO_HEADER_SIZE = 40


@dataclass
class BMPImage:
    """一张 BMP 图的全部原始信息。"""

    width: int
    height: int              # 保留符号：>0 自下而上存储，<0 自上而下存储
    bit_count: int           # 8 或 24
    row_size: int            # 每行字节数（含 4 字节对齐填充）
    off_bits: int            # 像素数据起始偏移
    palette: bytes           # 8bpp 为调色板原始字节；24bpp 为空
    pixels: bytearray        # 像素区（含行填充），按文件顺序
    file_header: bytearray   # 14 字节文件头（bfReserved 用于存信息长度）
    info_header: bytearray   # 40 字节信息头

    @property
    def abs_height(self) -> int:
        return abs(self.height)

    @property
    def channels_per_pixel(self) -> int:
        return 3 if self.bit_count == 24 else 1

    @property
    def usable_channels(self) -> int:
        """可承载 1 个 LSB 的通道总数（不含行填充）。"""
        return self.width * self.abs_height * self.channels_per_pixel

    @property
    def kind(self) -> str:
        return "24位真彩" if self.bit_count == 24 else "256色灰度"


def read_bmp(path: str | Path) -> BMPImage:
    """读取 BMP 文件并返回 BMPImage；不支持的格式抛出 ValueError。"""
    data = Path(path).read_bytes()
    if len(data) < FILE_HEADER_SIZE + INFO_HEADER_SIZE:
        raise ValueError("文件长度不足，无法容纳 BMP 头")
    if data[:2] != b"BM":
        raise ValueError("不是 BMP 文件（缺少 BM 标识）")

    off_bits = struct.unpack_from("<I", data, 10)[0]
    info_size = struct.unpack_from("<I", data, 14)[0]
    if info_size < INFO_HEADER_SIZE:
        raise ValueError(f"不支持的信息头长度 biSize={info_size}")
    width = struct.unpack_from("<i", data, 18)[0]
    height = struct.unpack_from("<i", data, 22)[0]
    planes = struct.unpack_from("<H", data, 26)[0]
    bit_count = struct.unpack_from("<H", data, 28)[0]
    compression = struct.unpack_from("<I", data, 30)[0]

    if planes != 1:
        raise ValueError(f"biPlanes 应为 1，实际为 {planes}")
    if compression != 0:
        raise ValueError("仅支持不压缩 BMP（biCompression=0）")
    if bit_count not in (8, 24):
        raise ValueError(f"仅支持 8/24 位 BMP，实际为 {bit_count} 位")
    if width <= 0 or height == 0:
        raise ValueError(f"非法尺寸：{width}×{height}")
    if off_bits < FILE_HEADER_SIZE + info_size or off_bits > len(data):
        raise ValueError(f"非法像素偏移 bfOffBits={off_bits}")

    row_size = ((width * bit_count + 31) // 32) * 4
    expected = row_size * abs(height)
    palette = bytes(data[FILE_HEADER_SIZE + info_size:off_bits])

    if bit_count == 8 and len(palette) < 4:
        raise ValueError("8 位灰度图缺少调色板数据")

    pixels = bytearray(data[off_bits:off_bits + expected])
    if len(pixels) != expected:
        raise ValueError(
            f"像素数据长度不符：需要 {expected} 字节，实际 {len(pixels)} 字节"
        )

    return BMPImage(
        width=width,
        height=height,
        bit_count=bit_count,
        row_size=row_size,
        off_bits=off_bits,
        palette=palette,
        pixels=pixels,
        file_header=bytearray(data[:FILE_HEADER_SIZE]),
        info_header=bytearray(data[FILE_HEADER_SIZE:FILE_HEADER_SIZE + info_size]),
    )


def save_bmp(img: BMPImage, path: str | Path) -> None:
    """把 BMPImage 写回合法的 BMP 文件。

    必须更新 bfSize（文件偏移 2）与 biSizeImage（文件偏移 34），
    否则部分查看器会拒绝打开或显示异常。
    """
    size_image = img.row_size * img.abs_height
    if len(img.pixels) < size_image:
        raise ValueError("像素缓冲长度不足，无法保存")

    file_header = bytearray(img.file_header)
    info_header = bytearray(img.info_header)

    header_len = FILE_HEADER_SIZE + len(info_header) + len(img.palette)
    padding = b""
    if header_len < img.off_bits:
        padding = b"\x00" * (img.off_bits - header_len)

    file_size = header_len + len(padding) + size_image
    struct.pack_into("<I", file_header, 2, file_size)
    struct.pack_into("<I", info_header, 20, size_image)  # biSizeImage 在信息头内偏移 20

    with open(path, "wb") as f:
        f.write(file_header)
        f.write(info_header)
        f.write(img.palette)
        f.write(padding)
        f.write(img.pixels[:size_image])
