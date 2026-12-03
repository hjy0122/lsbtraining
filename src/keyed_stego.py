#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""带密钥的随机间隔 LSB（负责人：组长 A，成员 B 协助测试）。

设计约束：
- 长度仍写入文件头 bfReserved（见 stego.py 方案 A）。
- 载荷 bit 只写入由密钥生成的伪随机位置。
- 收发双方使用相同 key 与 max_gap，必须生成完全一致的位置序列。

建议实现：LCG
    s = seed
    s = (1664525 * s + 1013904223) mod 2^32
    gap = 1 + s mod max_gap
    pos = pos + gap
"""

from __future__ import annotations

from .bmp_io import BMPImage


def embed_keyed(img: BMPImage, text: str, key: str, max_gap: int = 64) -> None:
    """按密钥生成的随机位置嵌入文本（任务 A-5）。"""
    raise NotImplementedError(
        "embed_keyed 尚未实现：请组长 A 按任务 A-5 完成密钥位置序列与嵌入"
    )


def extract_keyed(img: BMPImage, key: str, max_gap: int = 64) -> str:
    """按密钥生成的随机位置提取文本（任务 A-5）。"""
    raise NotImplementedError(
        "extract_keyed 尚未实现：请组长 A 按任务 A-5 完成密钥位置序列与提取"
    )
