#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把解压出的原始 BMP 整理为规范素材库。

规则：
- 24 位真彩 → images/originals/color24/color_xxx.bmp
- 256 色灰度 → images/originals/gray8/gray_xxx.bmp
- 生成 images/originals/manifest.csv 供全组共用
"""

import csv
import os
import shutil
import sys
from pathlib import Path

from inspect_bmp import parse_bmp_header

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "images" / "_raw"
GRAY_DIR = PROJECT_ROOT / "images" / "originals" / "gray8"
COLOR_DIR = PROJECT_ROOT / "images" / "originals" / "color24"
MANIFEST = PROJECT_ROOT / "images" / "originals" / "manifest.csv"


def main():
    if not RAW_DIR.exists():
        print(f"找不到原始素材目录：{RAW_DIR}")
        return 1

    GRAY_DIR.mkdir(parents=True, exist_ok=True)
    COLOR_DIR.mkdir(parents=True, exist_ok=True)

    rows = []
    used_names = set()

    for src in sorted(RAW_DIR.rglob("*")):
        if not src.is_file() or src.suffix.lower() != ".bmp":
            continue
        try:
            info = parse_bmp_header(str(src))
        except Exception as exc:
            print(f"[跳过] {src.name}: {exc}")
            continue

        prefix = "gray" if info["bit_count"] == 8 else "color"
        target_dir = GRAY_DIR if info["bit_count"] == 8 else COLOR_DIR
        stem = src.stem.lower()
        if prefix == "color" and stem.endswith("_color"):
            stem = stem[: -len("_color")]
        base = f"{prefix}_{stem}"
        name = f"{base}.bmp"
        index = 2
        while name in used_names:
            name = f"{base}_{index}.bmp"
            index += 1
        used_names.add(name)

        dst = target_dir / name
        shutil.copy2(src, dst)

        rows.append(
            {
                "文件": str(dst.relative_to(PROJECT_ROOT)).replace("\\", "/"),
                "类型": info["kind"],
                "宽": info["width"],
                "高": info["height"],
                "位深": info["bit_count"],
                "行字节": info["row_size"],
                "调色板字节": info["palette_bytes"],
                "像素偏移": info["off_bits"],
                "最大可嵌入字节(k=1)": info["capacity_bytes"],
                "是否符合512限制": "是" if info["width"] <= 512 and info["height"] <= 512 else "否",
                "原始相对路径": str(src.relative_to(RAW_DIR)).replace("\\", "/"),
            }
        )

    if not rows:
        print("没有可整理的 BMP 文件。")
        return 1

    with open(MANIFEST, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    gray = sum(1 for r in rows if r["位深"] == 8)
    color = len(rows) - gray
    print(f"已整理 {len(rows)} 张图：灰度 {gray} 张，真彩 {color} 张")
    print(f"素材目录：{GRAY_DIR}")
    print(f"          {COLOR_DIR}")
    print(f"清单文件：{MANIFEST}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
