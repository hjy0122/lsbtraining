#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""LSB 容量、长度与嵌入/提取（负责人：组长 A）。

接口已在第 1 周冻结，成员 B/C 按此调用，不要改签名。

长度存储采用“方案 A”：把载荷字节数写入 BMP 文件头的
bfReserved1 + bfReserved2（文件偏移 6，共 4 字节，小端）。
这样像素区可以全部用于承载信息，4×2（1 字节）与 4×4（2 字节）
两个满容量用例才能跑通。

bit 写入约定：
- 文本按 UTF-8 编码，字节按高位在前拆成 bit 流；
- 按文件顺序遍历可用通道（24bpp 为 B、G、R），
  每个通道依次使用第 0、1、…、k-1 位；
- 提取时使用完全相同的顺序。
"""

from __future__ import annotations

import struct
from typing import Iterator

from .bmp_io import BMPImage

LENGTH_HEADER_OFFSET = 6  # bfReserved1 的文件偏移
MAX_K = 8                 # 每个通道最多使用 8 个最低位


def _validate_k(k: int) -> None:
    if isinstance(k, bool) or not isinstance(k, int):
        raise TypeError("k 必须是整数")
    if not 1 <= k <= MAX_K:
        raise ValueError(f"k 必须在 1~{MAX_K} 之间")


def _ensure_length_field(img: BMPImage) -> None:
    if len(img.file_header) < LENGTH_HEADER_OFFSET + 4:
        raise ValueError("BMP 文件头长度不足，无法存放长度字段")


def max_capacity_bytes(img: BMPImage, k: int = 1) -> int:
    """计算最大可嵌入字节数。k 为每个通道使用的最低位数，默认 1。

    8bpp ：width × height × k / 8
    24bpp：width × height × 3 × k / 8
    长度头存放在 BMP 文件头保留字段中，不占用像素容量。
    """
    _validate_k(k)
    return (img.usable_channels * k) // 8


def write_length_to_header(img: BMPImage, length: int) -> None:
    """把载荷字节数写入文件头保留字段（4 字节，小端）。"""
    if isinstance(length, bool) or not isinstance(length, int):
        raise TypeError("length 必须是整数")
    if not 0 <= length <= 0xFFFFFFFF:
        raise ValueError("长度超出 4 字节无符号整数范围")
    _ensure_length_field(img)
    struct.pack_into("<I", img.file_header, LENGTH_HEADER_OFFSET, length)


def read_length_from_header(img: BMPImage) -> int:
    """从文件头保留字段读取载荷字节数。"""
    _ensure_length_field(img)
    return struct.unpack_from("<I", img.file_header, LENGTH_HEADER_OFFSET)[0]


def iter_usable_indices(img: BMPImage) -> Iterator[int]:
    """按文件顺序遍历可承载信息的像素字节下标（自动跳过行末填充）。"""
    per_row = img.width * img.channels_per_pixel
    if per_row > img.row_size:
        raise ValueError("图片行尺寸异常：有效像素超过行字节数")
    for y in range(img.abs_height):
        base = y * img.row_size
        for offset in range(per_row):
            yield base + offset


def embed_bytes(img: BMPImage, payload: bytes, k: int = 1) -> None:
    """定长模式：把字节串写入可用通道的 LSB，不写长度头。

    用于 JPEG 往返实验：图像经“画图”另存后会清零 bfReserved，
    收发双方改为约定固定字节数，提取时直接按 length 读取。

    异常：
        ValueError：载荷为空、超出容量、图片尺寸异常
    """
    if not isinstance(payload, (bytes, bytearray)):
        raise TypeError("payload 必须是 bytes")
    if not payload:
        raise ValueError("嵌入内容不能为空")

    _validate_k(k)
    capacity = max_capacity_bytes(img, k)
    if len(payload) > capacity:
        raise ValueError(
            f"信息过长：需要 {len(payload)} 字节，当前图片最多可嵌入 {capacity} 字节"
        )

    total_bits = len(payload) * 8
    bit_index = 0

    for pos in iter_usable_indices(img):
        for bit_offset in range(k):
            if bit_index >= total_bits:
                break
            bit = (payload[bit_index // 8] >> (7 - bit_index % 8)) & 1
            mask = 1 << bit_offset
            img.pixels[pos] = (img.pixels[pos] & ~mask) | (bit << bit_offset)
            bit_index += 1
        if bit_index >= total_bits:
            break

    if bit_index < total_bits:
        raise ValueError("像素容量不足，嵌入未完成")


def extract_bytes(img: BMPImage, length: int, k: int = 1) -> bytes:
    """定长模式：按约定长度读取字节串，不依赖长度头。

    异常：
        ValueError：长度非正、超过容量、像素数据不足
    """
    if isinstance(length, bool) or not isinstance(length, int):
        raise TypeError("length 必须是整数")
    if length <= 0:
        raise ValueError("提取长度必须为正整数")

    _validate_k(k)
    capacity = max_capacity_bytes(img, k)
    if length > capacity:
        raise ValueError(
            f"长度字段异常：{length} 字节，超过当前图片容量 {capacity} 字节"
        )

    payload = bytearray()
    value = 0
    filled = 0

    for pos in iter_usable_indices(img):
        for bit_offset in range(k):
            value = (value << 1) | ((img.pixels[pos] >> bit_offset) & 1)
            filled += 1
            if filled == 8:
                payload.append(value)
                value = 0
                filled = 0
                if len(payload) == length:
                    break
        if len(payload) == length:
            break

    if len(payload) != length:
        raise ValueError("像素数据不足，提取未完成")

    return bytes(payload)


def embed_text(img: BMPImage, text: str, k: int = 1) -> None:
    """把 UTF-8 文本嵌入 img.pixels，并写入长度头（方案 A）。

    参数：
        img  ：待修改的 BMPImage（调用方负责传入副本）
        text ：要嵌入的文本，按 UTF-8 计算字节数
        k    ：每个通道使用的最低位数，默认 1

    异常：
        ValueError：文本为空、超出容量、图片尺寸异常
    """
    if not isinstance(text, str):
        raise TypeError("text 必须是字符串")

    _ensure_length_field(img)
    payload = text.encode("utf-8")
    embed_bytes(img, payload, k)
    write_length_to_header(img, len(payload))


def extract_text(img: BMPImage, k: int = 1) -> str:
    """从 img.pixels 读取长度头并还原 UTF-8 文本。

    异常：
        ValueError：长度为 0、长度超过容量、数据不足或不是有效 UTF-8
    """
    length = read_length_from_header(img)
    if length == 0:
        raise ValueError("长度字段为 0：该图片可能未嵌入信息，或长度头已损坏")

    payload = extract_bytes(img, length, k)

    try:
        return payload.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError(
            "提取到的数据不是有效的 UTF-8 文本（可能未嵌入信息，或图像已被修改）"
        ) from exc
