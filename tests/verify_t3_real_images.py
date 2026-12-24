#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""T-3 真实图用例独立复核（负责人：成员 B）。

任务书 T-3 定义：256/512 灰度与真彩，中英文 → 全部一致，保存合法。
组长已在 tests/测试用例.csv 中代 B 补录 T11（512 灰度 gray_lake.bmp），
本脚本由 B 独立复核四类真实图 × 中英文，共 8 个用例。

复核内容（只用标准库 + 本项目模块，不调用任何图像处理库）：
  1. embed_text 嵌入 UTF-8 文本（方案 A 长度头）
  2. save_bmp 保存载密 BMP
  3. 保存合法性：read_bmp 成功、bfSize/biSizeImage/bfOffBits 自洽、
     像素区字节与文件一致
  4. 重开提取：extract_text 与原文逐字符一致
  5. LSB 特性：每个可用通道变化不超过 ±1，行填充字节未被改动

运行：python tests/verify_t3_real_images.py
"""

from __future__ import annotations

import struct
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src.bmp_io import read_bmp, save_bmp  # noqa: E402
from src.stego import embed_text, extract_text, iter_usable_indices  # noqa: E402

OUT_DIR = PROJECT_ROOT / "images/output"

CASES = [
    ("T3-G256", "images/originals/gray8/gray_test2.bmp", "中文",
     "LSB隐藏实验·中文测试2026！"),
    ("T3-G256", "images/originals/gray8/gray_test2.bmp", "英文",
     "LSB Stego real-image test 2026!"),
    ("T3-G512", "images/originals/gray8/gray_lake.bmp", "中文",
     "512灰度湖面图像·中文隐写验证！"),
    ("T3-G512", "images/originals/gray8/gray_lake.bmp", "英文",
     "512x512 grayscale lake, English payload."),
    ("T3-C256", "images/originals/color24/color_test2.bmp", "中文",
     "256真彩图像·中文与English混合OK!"),
    ("T3-C256", "images/originals/color24/color_test2.bmp", "英文",
     "256 true-color BMP, English payload 2026!"),
    ("T3-C512", "images/originals/color24/color_lena.bmp", "中文",
     "512真彩图像·中文隐写与保存合法性复核"),
    ("T3-C512", "images/originals/color24/color_lena.bmp", "英文",
     "512 true-color BMP, English payload 2026!"),
]


def check_saved_file(path: Path) -> tuple[bool, str]:
    """核对保存后的 BMP 头部字段自洽、像素区完整。"""
    raw = path.read_bytes()
    bf_size = struct.unpack_from("<I", raw, 2)[0]
    off_bits = struct.unpack_from("<I", raw, 10)[0]
    bi_size = struct.unpack_from("<I", raw, 14)[0]
    bi_size_image = struct.unpack_from("<I", raw, 34)[0]

    if bf_size != len(raw):
        return False, f"bfSize={bf_size} 与实际文件长度 {len(raw)} 不符"
    if bi_size_image != 0 and bi_size_image != len(raw) - off_bits:
        return False, f"biSizeImage={bi_size_image} 与像素区长度 {len(raw) - off_bits} 不符"
    img = read_bmp(path)
    expected_off = 14 + bi_size + len(img.palette)
    if off_bits < expected_off:
        return False, f"bfOffBits={off_bits} 小于头+调色板长度 {expected_off}"
    if len(img.pixels) != img.row_size * img.abs_height:
        return False, "像素区长度不符合 row_size × abs_height"
    return True, "头部字段自洽、像素区完整"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    passed = 0
    print(f"{'编号':<10} {'类型':<10} {'尺寸':<12} {'文本':<6} {'字节':<5} {'结果'}")
    print("-" * 76)

    for tag, rel, lang, text in CASES:
        src = PROJECT_ROOT / rel
        orig = read_bmp(src)
        img = read_bmp(src)  # 独立副本
        payload_len = len(text.encode("utf-8"))

        embed_text(img, text, 1)
        dst = OUT_DIR / f"t3_{tag.lower()}_{lang}.bmp"
        save_bmp(img, dst)

        ok, why = check_saved_file(dst)
        got = extract_text(read_bmp(dst), 1) if ok else ""

        # LSB 特性核对：可用通道变化 <=1，行填充字节未改动
        reopened = read_bmp(dst)
        usable = set(iter_usable_indices(reopened))
        max_delta = max(
            (abs(reopened.pixels[i] - orig.pixels[i]) for i in usable),
            default=0,
        )
        padding_changed = sum(
            i not in usable and reopened.pixels[i] != orig.pixels[i]
            for i in range(min(len(orig.pixels), len(reopened.pixels)))
        )
        changed = sum(
            reopened.pixels[i] != orig.pixels[i] for i in usable
        )

        conditions = [
            ok,
            got == text,
            max_delta <= 1,
            padding_changed == 0,
            changed > 0,
        ]
        success = all(conditions)
        if success:
            passed += 1
        status = "通过" if success else (
            f"失败({why if not ok else ''} "
            f"提取一致={got == text} 最大变化={max_delta} 填充改动={padding_changed} 改动数={changed})"
        )
        print(f"{tag:<10} {img.kind:<10} {img.width}x{img.abs_height:<8} "
              f"{lang:<6} {payload_len:<5} {status}")

    print("-" * 76)
    print(f"T-3 复核结果：{passed}/{len(CASES)} 通过")
    if passed != len(CASES):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
