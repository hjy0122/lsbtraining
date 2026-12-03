#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""BMP 素材检查工具。

只读取 BMP 文件头，不使用任何图像处理库。
用途：组长在分配任务前核对素材的尺寸、位深、像素区偏移与 LSB 容量。

用法：
    python tools/inspect_bmp.py images/originals
    python tools/inspect_bmp.py images/originals --csv images/originals/manifest.csv
"""

import argparse
import csv
import os
import struct
import sys


def parse_bmp_header(path):
    """解析 BMP 头部，返回素材信息字典；文件非法时抛出 ValueError。"""
    with open(path, "rb") as f:
        head = f.read(54)
        if len(head) < 54:
            raise ValueError("文件长度不足 54 字节")
        if head[:2] != b"BM":
            raise ValueError("不是 BMP 文件（缺少 BM 标识）")

        file_size = struct.unpack_from("<I", head, 2)[0]
        off_bits = struct.unpack_from("<I", head, 10)[0]
        info_size = struct.unpack_from("<I", head, 14)[0]
        width = struct.unpack_from("<i", head, 18)[0]
        height = struct.unpack_from("<i", head, 22)[0]
        planes = struct.unpack_from("<H", head, 26)[0]
        bit_count = struct.unpack_from("<H", head, 28)[0]
        compression = struct.unpack_from("<I", head, 30)[0]
        size_image = struct.unpack_from("<I", head, 34)[0]
        clr_used = struct.unpack_from("<I", head, 46)[0]

    if info_size < 40:
        raise ValueError(f"不支持的信息头长度 biSize={info_size}")
    if compression != 0:
        raise ValueError(f"仅支持不压缩 BMP，当前 biCompression={compression}")
    if bit_count not in (8, 24):
        raise ValueError(f"仅支持 8/24 位 BMP，当前 biBitCount={bit_count}")

    row_size = ((abs(width) * bit_count + 31) // 32) * 4
    palette_bytes = max(0, off_bits - 14 - info_size)

    if bit_count == 8:
        usable_channels = abs(width) * abs(height)
        kind = "256色灰度"
    else:
        usable_channels = abs(width) * abs(height) * 3
        kind = "24位真彩"

    return {
        "file": os.path.basename(path),
        "kind": kind,
        "width": abs(width),
        "height": abs(height),
        "bit_count": bit_count,
        "row_size": row_size,
        "palette_bytes": palette_bytes,
        "off_bits": off_bits,
        "size_image": size_image,
        "file_size": file_size,
        "capacity_bytes": usable_channels // 8,
        "bottom_up": height > 0,
    }


def iter_bmp_files(root):
    if os.path.isfile(root):
        yield root
        return
    for dirpath, _, filenames in os.walk(root):
        for name in filenames:
            if name.lower().endswith(".bmp"):
                yield os.path.join(dirpath, name)


def main():
    parser = argparse.ArgumentParser(description="检查 BMP 素材并统计 LSB 容量")
    parser.add_argument("path", help="BMP 文件或目录")
    parser.add_argument("--csv", help="把结果写入 CSV")
    args = parser.parse_args()

    rows = []
    errors = []
    for path in sorted(iter_bmp_files(args.path)):
        try:
            rows.append(parse_bmp_header(path))
        except Exception as exc:  # 素材检查工具，逐条记录而不是整体退出
            errors.append((path, str(exc)))

    if not rows:
        print("没有找到可解析的 BMP 文件。")
        for path, msg in errors:
            print(f"[跳过] {path}: {msg}")
        return 1

    header = f"{'类型':<10}{'宽':>5}{'高':>5}{'位深':>5}{'行字节':>7}{'调色板':>7}{'容量(B)':>9}  文件"
    print(header)
    print("-" * len(header))
    for r in rows:
        print(
            f"{r['kind']:<10}{r['width']:>5}{r['height']:>5}{r['bit_count']:>5}"
            f"{r['row_size']:>7}{r['palette_bytes']:>7}{r['capacity_bytes']:>9}  {r['file']}"
        )

    if errors:
        print("\n以下文件被跳过：")
        for path, msg in errors:
            print(f"  {path}: {msg}")

    if args.csv:
        os.makedirs(os.path.dirname(os.path.abspath(args.csv)), exist_ok=True)
        with open(args.csv, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
        print(f"\n已写入 CSV：{args.csv}")

    return 0 if not errors else 2


if __name__ == "__main__":
    sys.exit(main())
