#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成报告 1~4 节需要的两张示意图（成员 B）。

注意：实验代码红线是禁止用图像库处理载密图；本脚本只画报告插图，
不涉及任何 BMP 读写或嵌入提取，不属于实验代码，故可用 PIL。

产出：
    report/figures/BMP_structure.png    BMP 文件结构图（文件头/信息头/调色板/像素区）
    report/figures/bit_plane.png        位平面示意图（最低位 LSB 与视觉的关系）

运行：python tools/make_report_figures_b.py
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "report" / "figures"
FIG.mkdir(parents=True, exist_ok=True)

# 中文字体：优先微软雅黑，找不到退回默认
FONT_PATH = "C:/Windows/Fonts/msyh.ttc"


def font(size: int) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(FONT_PATH, size)
    except OSError:
        return ImageFont.load_default()


def bmp_structure() -> None:
    W, H = 1000, 460
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    f_title = font(26)
    f_head = font(20)
    f_body = font(17)

    d.text((30, 18), "图  BMP 文件结构（24 位真彩 / 8 位灰度）", fill="black", font=f_title)

    blocks = [
        (30, "文件头", "14 字节", "bfType=BM\nbfSize 文件大小\nbfOffBits 像素起点"),
        (270, "信息头", "40 字节", "biWidth / biHeight\nbiBitCount (8/24)\nbiCompression=0"),
        (510, "调色板", "8bpp 1024B", "256 项 × 4 字节\n(B,G,R,0)\n24bpp 时无"),
        (750, "像素区", "row×height", "自下而上逐行\n每行 4 字节对齐\nLSB 嵌在这里"),
    ]
    colors = [(200, 220, 245), (200, 240, 220), (250, 235, 190), (245, 210, 210)]
    for (x, name, size, desc), color in zip(blocks, colors, strict=True):
        d.rectangle([x, 90, x + 210, 250], fill=color, outline="black", width=2)
        d.text((x + 12, 104), name, fill="black", font=f_head)
        d.text((x + 12, 136), size, fill="black", font=f_body)
        for i, line in enumerate(desc.split("\n")):
            d.text((x + 12, 170 + i * 26), line, fill="black", font=f_body)

    for x in (240, 480, 720):
        d.line([x, 170, x + 28, 170], fill="black", width=2)
        d.polygon([(x + 28, 170), (x + 20, 165), (x + 20, 175)], fill="black")

    d.text((30, 290), "关键偏移（相对于文件起始）：", fill="black", font=f_head)
    rows = [
        "偏移 2  ：bfSize       文件大小，4 字节",
        "偏移 10 ：bfOffBits    像素数据起始偏移",
        "偏移 14 ：biSize       信息头长度，通常 40",
        "偏移 18 ：biWidth      图像宽度（像素）",
        "偏移 22 ：biHeight     图像高度（有符号，正=自下而上）",
        "偏移 28 ：biBitCount   位深，8 或 24",
        "偏移 30 ：biCompression 压缩方式，本实验为 0（不压缩）",
        "偏移 34 ：biSizeImage  像素区字节数 = row_size × abs(height)",
    ]
    for i, row in enumerate(rows):
        d.text((40, 325 + i * 16), row, fill="black", font=font(14))

    out = FIG / "BMP_structure.png"
    img.save(out)
    print(f"[生成] {out.relative_to(ROOT)}")


def bit_plane() -> None:
    W, H = 1000, 520
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    d.text((30, 16), "图  位平面示意图：改最低位对视觉的影响最小", fill="black", font=font(24))

    d.text((40, 66), "一个字节的 8 个位（以像素值 183 = 10110111 为例）：", fill="black", font=font(18))
    bits = list("10110111")
    colors = [(255, 230, 230)] * 7 + [(255, 160, 160)]
    for i, (b, c) in enumerate(zip(bits, colors, strict=True)):
        x = 60 + i * 70
        d.rectangle([x, 105, x + 56, 165], fill=c, outline="black", width=2)
        d.text((x + 20, 116), b, fill="black", font=font(28))
        d.text((x + 10, 172), f"bit{7 - i}", fill="black", font=font(15))
    d.text((60 + 7 * 70, 205), "↑ 最低位 LSB（权重 1），改动只影响 1/255", fill="black", font=font(17))
    d.text((60, 205), "高位 MSB（权重 128）", fill="black", font=font(17))

    d.text((40, 260), "改动不同位对像素值的影响：", fill="black", font=font(18))
    samples = [
        ("改 bit7（±128）", "183 → 55 或 311（溢出）", "肉眼明显变黑/变白"),
        ("改 bit4（±16）", "183 → 167 或 199", "颜色明显变化"),
        ("改 bit0（±1）", "183 → 182 或 184", "肉眼完全看不出"),
    ]
    for i, (title, val, note) in enumerate(samples):
        y = 300 + i * 42
        d.text((50, y), title, fill="black", font=font(17))
        d.text((280, y), val, fill="black", font=font(17))
        d.text((540, y), note, fill="black", font=font(17))

    d.rectangle([40, 435, 960, 500], fill=(235, 245, 255), outline="black", width=1)
    d.text((55, 446), "结论：LSB 替换把秘密 bit 写进每个通道的最低位，", fill="black", font=font(17))
    d.text((55, 472), "像素值最多变 1，人眼不可见——这是 LSB 隐藏可行的根本原因。", fill="black", font=font(17))

    out = FIG / "bit_plane.png"
    img.save(out)
    print(f"[生成] {out.relative_to(ROOT)}")


if __name__ == "__main__":
    bmp_structure()
    bit_plane()
    print("报告插图生成完成。")
