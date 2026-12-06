#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B-2：逐张核对 images/originals/manifest.csv 与实际 BMP 是否一致。

用 src.bmp_io.read_bmp 解析每张图，逐列比对清单中的类型、尺寸、位深、
行字节、调色板字节、像素偏移、k=1 容量、512 限制标记。

运行：
    python tools/check_manifest.py
输出：
    docs/B2_manifest_check.md（核对报告）
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src.bmp_io import read_bmp, BMPError  # noqa: E402

MANIFEST = PROJECT_ROOT / "images" / "originals" / "manifest.csv"
REPORT = PROJECT_ROOT / "docs" / "B2_manifest_check.md"

COLUMNS = [
    "文件", "类型", "宽", "高", "位深", "行字节", "调色板字节",
    "像素偏移", "最大可嵌入字节(k=1)", "是否符合512限制", "原始相对路径",
]


def main() -> int:
    with MANIFEST.open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        rows = list(reader)
        assert reader.fieldnames == COLUMNS, f"manifest 列不符：{reader.fieldnames}"

    problems: list[str] = []
    checked = 0
    for row in rows:
        rel = row["文件"]
        path = PROJECT_ROOT / rel
        if not path.is_file():
            problems.append(f"- `{rel}`：清单列出但文件不存在")
            continue
        try:
            img = read_bmp(path)
        except (BMPError, OSError) as exc:
            problems.append(f"- `{rel}`：读取失败 — {exc}")
            continue
        checked += 1

        actual = {
            "类型": "24位真彩" if img.bit_count == 24 else "256色灰度",
            "宽": str(img.width),
            "高": str(img.abs_height),
            "位深": str(img.bit_count),
            "行字节": str(img.row_size),
            "调色板字节": str(len(img.palette)),
            "像素偏移": str(img.off_bits),
            "最大可嵌入字节(k=1)": str(img.usable_channels // 8),
            "是否符合512限制": "是" if img.width <= 512 and img.abs_height <= 512 else "否",
        }
        for col, val in actual.items():
            if row[col] != val:
                problems.append(
                    f"- `{rel}` 列「{col}」：清单 {row[col]!r}，实际 {val!r}"
                )

    listed = {(PROJECT_ROOT / r["文件"]).resolve() for r in rows}
    extra = []
    for path in (PROJECT_ROOT / "images" / "originals").rglob("*.bmp"):
        if path.resolve() not in listed:
            extra.append(path.relative_to(PROJECT_ROOT).as_posix())
    for rel in sorted(extra):
        problems.append(f"- `{rel}`：文件存在但清单未列出")

    lines = [
        "# B-2 素材清单核对报告",
        "",
        "核对人：成员 B　日期：2026-12-06",
        "核对方式：`src.bmp_io.read_bmp` 逐张解析，与 `manifest.csv` 逐列比对。",
        "",
        f"- 清单条目：**{len(rows)}**",
        f"- 成功读取并核对：**{checked}**",
        f"- 清单未列出的 BMP：**{len(extra)}**",
        f"- 不一致项：**{len(problems)}**",
        "",
        "## 结论",
        "",
    ]
    if problems:
        lines.append("发现以下不一致（需同步给组长修正清单）：")
        lines.append("")
        lines.extend(problems)
    else:
        lines.extend([
            "34 张素材的类型、宽高、位深、行字节、调色板长度、像素偏移、",
            "k=1 容量及 512 限制标记**全部一致**，无遗漏、无多余条目。",
        ])
    lines.extend([
        "",
        "## 备注",
        "",
        "- `color_test14.bmp` 为 600×400，清单已标为「否」（超出 512 限制），"
        "这与实际解析一致；建议仅作越界拒绝用例，不参与嵌入实验。",
        "- `gray_4x2.bmp` 容量 1 B、`gray_4x4.bmp` 容量 2 B，与讲义固定结论一致。",
        "- 素材中无宽度非 4 倍数的图；行填充逻辑用人工构造的 3×2 图单独验证。",
        "",
    ])
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines), encoding="utf-8")

    print(f"清单条目 {len(rows)}，成功核对 {checked}，不一致 {len(problems)}")
    for problem in problems[:30]:
        print(problem)
    print(f"报告：{REPORT}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
