#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""带密钥的随机间隔 LSB（负责人：组长 A，任务 A-5）。

设计约束：
- 长度仍写入文件头 bfReserved（沿用 stego.py 的方案 A），不占像素容量；
- 载荷 bit 只写入由密钥生成的伪随机位置；
- 收发双方使用相同 key 与 max_gap，生成完全一致的位置序列。

算法：
1. 密钥经 SHA-256 取前 4 字节作为 32 位种子；
2. 用线性同余发生器生成伪随机步长：
       s = (1664525 * s + 1013904223) mod 2^32
       gap = 1 + s mod max_gap
       pos = 上一个位置 + gap
3. pos 是在“可用通道序列”（按文件顺序、跳过行填充）中的下标，
   每个被选中的通道只写入 1 个最低位；
4. 容量约为 可用通道数 / 平均间隔，平均间隔 ≈ (max_gap + 1) / 2。

与连续 LSB 相比，随机间隔降低了嵌入密度，换取“不知道密钥就难以定位 bit”的安全性。
"""

from __future__ import annotations

import hashlib
from typing import Iterator

from .bmp_io import BMPImage
from .stego import (
    iter_usable_indices,
    read_length_from_header,
    write_length_to_header,
)

LCG_A = 1664525
LCG_C = 1013904223
LCG_MASK = 0xFFFFFFFF
DEFAULT_MAX_GAP = 64


def _validate_max_gap(max_gap: int) -> None:
    if isinstance(max_gap, bool) or not isinstance(max_gap, int):
        raise TypeError("max_gap 必须是整数")
    if max_gap < 1:
        raise ValueError("max_gap 必须大于等于 1")


def _seed_from_key(key: str) -> int:
    if not isinstance(key, str):
        raise TypeError("key 必须是字符串")
    if not key:
        raise ValueError("key 不能为空")
    digest = hashlib.sha256(key.encode("utf-8")).digest()
    return int.from_bytes(digest[:4], "big")


def _iter_positions(seed: int, max_gap: int, total_bits: int) -> Iterator[int]:
    """生成递增的伪随机位置，直到耗尽可用 bit 数。"""
    state = seed
    pos = -1
    while True:
        state = (LCG_A * state + LCG_C) & LCG_MASK
        pos += 1 + state % max_gap
        if pos >= total_bits:
            return
        yield pos


def _count_positions(seed: int, max_gap: int, total_bits: int) -> int:
    return sum(1 for _ in _iter_positions(seed, max_gap, total_bits))


def _iter_keyed_byte_indices(
    img: BMPImage, seed: int, max_gap: int
) -> Iterator[int]:
    """把随机位置序列映射为像素字节下标（跳过行填充）。"""
    targets = _iter_positions(seed, max_gap, img.usable_channels)
    target = next(targets, None)
    if target is None:
        return
    for index, pos in enumerate(iter_usable_indices(img)):
        if index == target:
            yield pos
            target = next(targets, None)
            if target is None:
                return


def iter_keyed_indices(img: BMPImage, key: str, max_gap: int = DEFAULT_MAX_GAP) -> Iterator[int]:
    """公开的位置序列，供实验与报告展示：按密钥生成被选中的像素字节下标。"""
    _validate_max_gap(max_gap)
    yield from _iter_keyed_byte_indices(img, _seed_from_key(key), max_gap)


def keyed_capacity_bytes(
    img: BMPImage, key: str, max_gap: int = DEFAULT_MAX_GAP
) -> int:
    """当前密钥与 max_gap 下的最大可嵌入字节数（按实际位置序列统计）。"""
    _validate_max_gap(max_gap)
    seed = _seed_from_key(key)
    return _count_positions(seed, max_gap, img.usable_channels) // 8


def embed_keyed(
    img: BMPImage, text: str, key: str, max_gap: int = DEFAULT_MAX_GAP
) -> None:
    """按密钥生成的随机位置嵌入 UTF-8 文本，长度写入文件头。

    异常：
        TypeError：text 不是字符串、key 不是字符串、max_gap 不是整数
        ValueError：key 为空、text 为空、max_gap < 1、载荷超过容量
    """
    if not isinstance(text, str):
        raise TypeError("text 必须是字符串")
    _validate_max_gap(max_gap)
    seed = _seed_from_key(key)

    payload = text.encode("utf-8")
    if not payload:
        raise ValueError("嵌入内容不能为空")

    max_bytes = _count_positions(seed, max_gap, img.usable_channels) // 8
    if len(payload) > max_bytes:
        raise ValueError(
            f"信息过长：需要 {len(payload)} 字节，当前密钥与 max_gap={max_gap} "
            f"下最多可嵌入 {max_bytes} 字节"
        )

    total_bits = len(payload) * 8
    bit_index = 0
    for pos in _iter_keyed_byte_indices(img, seed, max_gap):
        bit = (payload[bit_index // 8] >> (7 - bit_index % 8)) & 1
        img.pixels[pos] = (img.pixels[pos] & 0xFE) | bit
        bit_index += 1
        if bit_index >= total_bits:
            break

    if bit_index < total_bits:
        raise ValueError("像素容量不足，嵌入未完成")

    write_length_to_header(img, len(payload))


def extract_keyed(
    img: BMPImage, key: str, max_gap: int = DEFAULT_MAX_GAP
) -> str:
    """按密钥生成的随机位置提取文本。

    异常：
        ValueError：长度为 0、长度超过容量、数据不足，或密钥/max_gap 不正确导致乱码
    """
    _validate_max_gap(max_gap)
    seed = _seed_from_key(key)

    length = read_length_from_header(img)
    if length == 0:
        raise ValueError("长度字段为 0：该图片可能未嵌入信息，或长度头已损坏")

    max_bytes = _count_positions(seed, max_gap, img.usable_channels) // 8
    if length > max_bytes:
        raise ValueError(
            f"长度字段异常：{length} 字节，超过当前密钥与 max_gap={max_gap} "
            f"下的容量 {max_bytes} 字节"
        )

    payload = bytearray()
    value = 0
    filled = 0
    for pos in _iter_keyed_byte_indices(img, seed, max_gap):
        value = (value << 1) | (img.pixels[pos] & 1)
        filled += 1
        if filled == 8:
            payload.append(value)
            value = 0
            filled = 0
            if len(payload) == length:
                break

    if len(payload) != length:
        raise ValueError("像素数据不足，提取未完成")

    try:
        return payload.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError(
            "提取到的数据不是有效的 UTF-8 文本（密钥或 max_gap 不正确，或图像已被修改）"
        ) from exc
