#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""冒烟测试：验证素材、BMP 读写、容量公式与接口占位。

运行：
    python tests/smoke_test.py
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src import keyed_stego, stego  # noqa: E402
from src.bmp_io import read_bmp, save_bmp  # noqa: E402

CASES = [
    ("images/originals/gray8/gray_4x2.bmp", 8, 1),
    ("images/originals/gray8/gray_4x4.bmp", 8, 2),
    ("images/originals/gray8/gray_16x16.bmp", 8, 32),
    ("images/originals/gray8/gray_test2.bmp", 8, 8192),
    ("images/originals/color24/color_test2.bmp", 24, 24576),
    ("images/originals/color24/color_lena.bmp", 24, 98304),
]

failures = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(f"[{'通过' if ok else '失败'}] {name}" + (f"：{detail}" if detail else ""))
    if not ok:
        failures.append(name)


def main() -> int:
    for rel, bit_count, expected_capacity in CASES:
        path = PROJECT_ROOT / rel
        try:
            img = read_bmp(path)
        except Exception as exc:
            check(f"读取 {rel}", False, str(exc))
            continue

        check(f"{rel} 位深", img.bit_count == bit_count, f"{img.bit_count}")
        actual_capacity = stego.max_capacity_bytes(img)
        check(
            f"{rel} 容量",
            actual_capacity == expected_capacity,
            f"{actual_capacity} 字节（期望 {expected_capacity}）",
        )
        usable = sum(1 for _ in stego.iter_usable_indices(img))
        check(
            f"{rel} 可用通道数",
            usable == img.usable_channels,
            f"{usable} / {img.usable_channels}",
        )

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "roundtrip.bmp"
            save_bmp(img, out)
            reloaded = read_bmp(out)
            check(
                f"{rel} 保存后重读一致",
                reloaded.pixels == img.pixels
                and reloaded.width == img.width
                and reloaded.height == img.height
                and reloaded.bit_count == img.bit_count,
            )

    tiny = read_bmp(PROJECT_ROOT / CASES[0][0])
    stego.embed_text(tiny, "?")
    check("4×2 嵌入/提取冒烟", stego.extract_text(tiny) == "?", "应还原 ?")

    keyed_img = read_bmp(PROJECT_ROOT / "images/originals/gray8/gray_test2.bmp")
    keyed_stego.embed_keyed(keyed_img, "LSB-keyed", "key", 16)
    check(
        "密钥随机间隔冒烟",
        keyed_stego.extract_keyed(keyed_img, "key", 16) == "LSB-keyed",
        "256 灰度、max_gap=16",
    )

    print("-" * 60)
    if failures:
        print(f"冒烟测试未通过：{len(failures)} 项")
        return 1
    print("冒烟测试全部通过。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
