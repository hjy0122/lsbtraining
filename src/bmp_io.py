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


class BMPError(ValueError):
    """BMP 格式错误。继承 ValueError，保持对既有调用方的兼容。"""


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
    """读取 BMP 文件并返回 BMPImage；格式错误抛出 BMPError（ValueError 子类）。"""
    try:
        data = Path(path).read_bytes()
    except OSError as exc:
        raise BMPError(f"无法读取文件 {path}：{exc}") from exc

    if len(data) < FILE_HEADER_SIZE + INFO_HEADER_SIZE:
        raise BMPError("文件长度不足，无法容纳 BMP 头")
    if data[:2] != b"BM":
        raise BMPError("不是 BMP 文件（缺少 BM 标识）")

    off_bits = struct.unpack_from("<I", data, 10)[0]
    info_size = struct.unpack_from("<I", data, 14)[0]
    if info_size < INFO_HEADER_SIZE:
        raise BMPError(f"不支持的信息头长度 biSize={info_size}")
    if len(data) < FILE_HEADER_SIZE + info_size:
        raise BMPError(
            f"信息头被截断：声明 biSize={info_size}，文件仅 {len(data)} 字节"
        )
    width = struct.unpack_from("<i", data, 18)[0]
    height = struct.unpack_from("<i", data, 22)[0]
    planes = struct.unpack_from("<H", data, 26)[0]
    bit_count = struct.unpack_from("<H", data, 28)[0]
    compression = struct.unpack_from("<I", data, 30)[0]
    clr_used = struct.unpack_from("<I", data, 46)[0]

    if planes != 1:
        raise BMPError(f"biPlanes 应为 1，实际为 {planes}")
    if compression != 0:
        raise BMPError("仅支持不压缩 BMP（biCompression=0）")
    if bit_count not in (8, 24):
        raise BMPError(f"仅支持 8/24 位 BMP，实际为 {bit_count} 位")
    if width <= 0 or height == 0:
        raise BMPError(f"非法尺寸：{width}×{height}")
    if off_bits < FILE_HEADER_SIZE + info_size or off_bits > len(data):
        raise BMPError(f"非法像素偏移 bfOffBits={off_bits}")

    # 非 4 倍数宽度必须用通用对齐公式；行填充保留在 pixels 中但不参与 LSB 嵌入。
    row_size = ((width * bit_count + 31) // 32) * 4
    expected = row_size * abs(height)
    palette = bytes(data[FILE_HEADER_SIZE + info_size:off_bits])

    # 调色板严格校验：8bpp 项数由 biClrUsed 决定（0 按 256 项），每项 4 字节。
    if bit_count == 8:
        palette_entries = clr_used or 256
        palette_expected = palette_entries * 4
        if len(palette) != palette_expected:
            raise BMPError(
                f"8 位图调色板长度异常：biClrUsed={clr_used}，期望 "
                f"{palette_expected} 字节，实际 {len(palette)} 字节"
            )

    pixels = bytearray(data[off_bits:off_bits + expected])
    if len(pixels) != expected:
        raise BMPError(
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
    if not isinstance(img, BMPImage):
        raise BMPError("save_bmp 需要 BMPImage 对象")
    if len(img.file_header) < FILE_HEADER_SIZE:
        raise BMPError("文件头不足 14 字节")
    if len(img.info_header) < INFO_HEADER_SIZE:
        raise BMPError("信息头不足 40 字节")
    if img.file_header[:2] != b"BM":
        raise BMPError("文件头缺少 BM 标识")

    hdr_width = struct.unpack_from("<i", img.info_header, 4)[0]
    hdr_height = struct.unpack_from("<i", img.info_header, 8)[0]
    hdr_bits = struct.unpack_from("<H", img.info_header, 14)[0]
    if (hdr_width, hdr_height, hdr_bits) != (img.width, img.height, img.bit_count):
        raise BMPError("信息头与 BMPImage 字段不一致")
    expected_row = ((img.width * img.bit_count + 31) // 32) * 4
    if expected_row != img.row_size:
        raise BMPError(
            f"row_size 不一致：按头部推算 {expected_row}，对象记录 {img.row_size}"
        )

    size_image = img.row_size * img.abs_height
    if len(img.pixels) < size_image:
        raise BMPError("像素缓冲长度不足，无法保存")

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
