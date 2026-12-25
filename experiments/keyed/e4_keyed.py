#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""E4 带密钥随机间隔 LSB：三组 max_gap 实验（负责人：组长 A，B 交叉测试）。

对 256×256 24 位真彩图，分别用 max_gap = 16 / 64 / 256：
1. 统计该密钥下的实际容量；
2. 嵌入同一段中英文文本，验证正确密钥可还原；
3. 用错误密钥提取，记录乱码或报错；
4. 统计被修改的像素字节数与最大异或值；
5. 保存载密图到 images/output/，结果表写入 experiments/keyed/e4_results.csv。

运行：
    python experiments/keyed/e4_keyed.py
"""

from __future__ import annotations

import copy
import csv
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from src.bmp_io import read_bmp, save_bmp  # noqa: E402
from src.keyed_stego import (  # noqa: E402
    iter_keyed_indices,
    embed_keyed,
    extract_keyed,
    keyed_capacity_bytes,
)

SOURCE = PROJECT_ROOT / "images/originals/color24/color_test2.bmp"
OUTPUT_DIR = PROJECT_ROOT / "images/output"
RESULT_CSV = PROJECT_ROOT / "experiments/keyed/e4_results.csv"

KEY = "lsb-2026-group3"
TEXT = "信息安全 LSB 密钥随机间隔实验：Info Hiding 2026。"
GAPS = (16, 64, 256)


from src.stego import embed_text, extract_text, max_capacity_bytes


def run_case(source_img, max_gap: int) -> dict:
    img = copy.deepcopy(source_img)
    before = bytes(img.pixels)
    if max_gap:
        capacity = keyed_capacity_bytes(img, KEY, max_gap)
        embed_keyed(img, TEXT, KEY, max_gap)
        indices = iter_keyed_indices(img, KEY, max_gap)
        # 本实验的 256 宽真彩图无行填充，物理下标等于有效通道编号。
        n = len(TEXT.encode("utf-8")) * 8
        last = [next(indices) for _ in range(n)][-1]
        mean = (last + 1) / n
    else:
        capacity = max_capacity_bytes(img)
        embed_text(img, TEXT)
        mean = 1
    out = OUTPUT_DIR / (f"E4_keyed_gap{max_gap}.bmp" if max_gap else "E4_plain.bmp")
    save_bmp(img, out)
    img = read_bmp(out)
    extracted = extract_keyed(img, KEY, max_gap) if max_gap else extract_text(img)
    correct_ok = extracted == TEXT
    wrong_result = "不适用"
    if max_gap:
        try:
            wrong = extract_keyed(img, "wrong-key", max_gap)
            wrong_result = "误还原" if wrong == TEXT else "可解码但内容不同"
        except ValueError as exc:
            if not isinstance(exc.__cause__, UnicodeDecodeError):
                raise
            wrong_result = "UTF-8 解码失败"

    modified = sum(1 for a, b in zip(before, img.pixels) if a != b)
    max_xor = max((a ^ b for a, b in zip(before, img.pixels)), default=0)

    return {
        "max_gap": max_gap or "连续",
        "平均间隔": round(mean, 4),
        "容量字节": capacity,
        "嵌入字节": len(TEXT.encode("utf-8")),
        "正确密钥": "还原一致" if correct_ok else "不一致",
        "错误密钥": wrong_result,
        "修改字节数": modified,
        "最大异或": max_xor,
        "载密图": out.relative_to(PROJECT_ROOT).as_posix(),
    }


def main() -> int:
    source = read_bmp(SOURCE)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    RESULT_CSV.parent.mkdir(parents=True, exist_ok=True)

    rows = [run_case(source, gap) for gap in (0, *GAPS)]

    with RESULT_CSV.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    print(f"源图：{SOURCE.relative_to(PROJECT_ROOT).as_posix()} "
          f"({source.width}×{source.abs_height}, {source.bit_count}bpp)")
    print(f"文本：{len(TEXT.encode('utf-8'))} 字节；密钥：{KEY}")
    print("| max_gap | 平均间隔 | 容量 B | 嵌入 B | 正确密钥 | 错误密钥 | 修改字节 | 最大异或 |")
    print("|---|---|---|---|---|---|---|---|")
    for row in rows:
        print(
            f"| {row['max_gap']} | {row['平均间隔']} | {row['容量字节']} | "
            f"{row['嵌入字节']} | {row['正确密钥']} | {row['错误密钥']} | "
            f"{row['修改字节数']} | {row['最大异或']} |"
        )
    print(f"结果已写入：{RESULT_CSV.relative_to(PROJECT_ROOT).as_posix()}")

    ok = all(row["正确密钥"] == "还原一致" and row["错误密钥"] != "误还原" and row["最大异或"] <= 1 for row in rows)
    print("连续对照及 E4 三组实验通过。" if ok else "E4 实验存在异常，请检查。")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
