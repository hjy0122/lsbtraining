#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""组长 A 第一周（A-2）与核心算法（A-3）的自测。

覆盖：
1. 容量公式：8/24 位、k=1/2、异常 k；
2. 长度头：读写、边界、保存后持久化；
3. 嵌入/提取：4×2、4×4、灰度、真彩、中文、k=2；
4. 负向用例：超容量、空文本、未嵌入提取、错误类型；
5. 只修改最低 k 位。

运行：
    python tests/test_stego_core.py
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src import stego  # noqa: E402
from src.bmp_io import read_bmp, save_bmp  # noqa: E402

GRAY_4X2 = "images/originals/gray8/gray_4x2.bmp"
GRAY_4X4 = "images/originals/gray8/gray_4x4.bmp"
GRAY_8X8 = "images/originals/gray8/gray_8x8.bmp"
GRAY_16X16 = "images/originals/gray8/gray_16x16.bmp"
GRAY_256 = "images/originals/gray8/gray_test2.bmp"
GRAY_512 = "images/originals/gray8/gray_lake.bmp"
COLOR_256 = "images/originals/color24/color_test2.bmp"
COLOR_LENA = "images/originals/color24/color_lena.bmp"

failures: list[str] = []


def load(rel: str):
    return read_bmp(PROJECT_ROOT / rel)


def check(name: str, ok: bool, detail: str = "") -> None:
    print(f"[{'通过' if ok else '失败'}] {name}" + (f"：{detail}" if detail else ""))
    if not ok:
        failures.append(name)


def expect_error(name: str, exc_type: type[BaseException], fn) -> None:
    try:
        fn()
    except exc_type:
        check(name, True)
    except Exception as exc:  # noqa: BLE001 - 测试需要报告实际异常类型
        check(name, False, f"期望 {exc_type.__name__}，实际 {type(exc).__name__}: {exc}")
    else:
        check(name, False, "未抛出异常")


def test_capacity() -> None:
    print("\n== 容量公式 ==")
    cases = [
        (GRAY_4X2, 1, 1),
        (GRAY_4X4, 1, 2),
        (GRAY_16X16, 1, 32),
        (GRAY_256, 1, 8192),
        (GRAY_512, 1, 32768),
        (COLOR_256, 1, 24576),
        (COLOR_LENA, 1, 98304),
    ]
    for rel, k, expected in cases:
        img = load(rel)
        actual = stego.max_capacity_bytes(img, k)
        check(f"{rel} k={k}", actual == expected, f"{actual} 字节（期望 {expected}）")

    img4 = load(GRAY_4X4)
    check("4×4 k=2 容量翻倍", stego.max_capacity_bytes(img4, 2) == 4)
    lena = load(COLOR_LENA)
    check("LENA k=2 容量翻倍", stego.max_capacity_bytes(lena, 2) == 196608)

    for bad in (0, 9, -1):
        expect_error(
            f"非法 k={bad}", ValueError, lambda bad=bad: stego.max_capacity_bytes(img4, bad)
        )
    expect_error("k 为浮点", TypeError, lambda: stego.max_capacity_bytes(img4, 1.5))
    expect_error("k 为布尔", TypeError, lambda: stego.max_capacity_bytes(img4, True))


def test_length_header() -> None:
    print("\n== 长度头 ==")
    img = load(GRAY_4X2)
    for value in (0, 1, 255, 65536, 0xFFFFFFFF):
        stego.write_length_to_header(img, value)
        actual = stego.read_length_from_header(img)
        check(f"长度 {value} 读写", actual == value, f"读回 {actual}")

    expect_error("长度 -1", ValueError, lambda: stego.write_length_to_header(img, -1))
    expect_error(
        "长度 2^32", ValueError, lambda: stego.write_length_to_header(img, 0x100000000)
    )
    expect_error("长度为布尔", TypeError, lambda: stego.write_length_to_header(img, True))
    expect_error("长度为浮点", TypeError, lambda: stego.write_length_to_header(img, 1.5))

    stego.write_length_to_header(img, 7)
    before_pixels = bytes(img.pixels)
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "header.bmp"
        save_bmp(img, out)
        reloaded = read_bmp(out)
        check("长度头保存后持久化", stego.read_length_from_header(reloaded) == 7)
        check("写长度头不影响像素", bytes(reloaded.pixels) == before_pixels)


def test_roundtrip() -> None:
    print("\n== 嵌入/提取闭环 ==")
    cases = [
        (GRAY_4X2, "?"),
        (GRAY_4X4, "?S"),
        (GRAY_16X16, "LSB-Info"),
        (GRAY_256, "信息安全 LSB 隐写实验：第一周闭环验证。"),
        (GRAY_512, "512×512 灰度图中英文混排：LSB roundtrip T-3。"),
        (COLOR_256, "A" * 100),
        (COLOR_LENA, "Lena-" + "x" * 200),
        (COLOR_LENA, "Lena 真彩中文：信息安全 LSB 隐藏实验。"),
    ]

    for rel, text in cases:
        img = load(rel)
        before = bytes(img.pixels)
        stego.embed_text(img, text)
        extracted = stego.extract_text(img)
        check(f"{rel} 往返", extracted == text)
        check(
            f"{rel} 长度头",
            stego.read_length_from_header(img) == len(text.encode("utf-8")),
        )

        diff = [a ^ b for a, b in zip(before, img.pixels) if a != b]
        check(
            f"{rel} 只改 LSB",
            all(value <= 1 for value in diff),
            f"最大异或值 {max(diff) if diff else 0}",
        )

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "stego.bmp"
            save_bmp(img, out)
            reloaded = read_bmp(out)
            check(f"{rel} 保存后提取", stego.extract_text(reloaded) == text)

    print("\n== k=2 ==")
    img8 = load(GRAY_8X8)
    text16 = "0123456789ABCDEF"
    before8 = bytes(img8.pixels)
    stego.embed_text(img8, text16, k=2)
    check("8×8 k=2 往返", stego.extract_text(img8, k=2) == text16)
    diff8 = [a ^ b for a, b in zip(before8, img8.pixels) if a != b]
    check("8×8 k=2 只改低 2 位", all(value <= 3 for value in diff8))

    expect_error(
        "8×8 k=2 超容量",
        ValueError,
        lambda: stego.embed_text(load(GRAY_8X8), "0123456789ABCDEFG", k=2),
    )


def test_fixed_mode() -> None:
    print("\n== 定长模式（JPEG 实验用）==")
    cases = [
        (GRAY_4X2, b"?", 1),
        (GRAY_4X4, b"?S", 2),
        (COLOR_256, b"JPEG-FIXED-16B!!", 16),
    ]
    for rel, payload, length in cases:
        img = load(rel)
        stego.embed_bytes(img, payload)
        check(f"{rel} 定长往返", stego.extract_bytes(img, length) == payload)
        check(
            f"{rel} 定长不写长度头",
            stego.read_length_from_header(img) == 0,
            f"实际 {stego.read_length_from_header(img)}",
        )

    # 模拟“画图”另存：bfReserved 被清零后仍可凭约定长度提取
    img = load(COLOR_256)
    payload = b"JPEG-FIXED-16B!!"
    stego.embed_bytes(img, payload)
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "fixed.bmp"
        save_bmp(img, out)
        saved = read_bmp(out)
        saved.file_header[6:10] = b"\x00\x00\x00\x00"  # 长度头丢失
        resaved = Path(tmp) / "paint_roundtrip.bmp"
        save_bmp(saved, resaved)
        reloaded = read_bmp(resaved)
        check(
            "长度头丢失后定长提取",
            stego.extract_bytes(reloaded, len(payload)) == payload,
        )

    expect_error(
        "4×4 定长嵌入 AbCd",
        ValueError,
        lambda: stego.embed_bytes(load(GRAY_4X4), b"AbCd"),
    )
    expect_error(
        "定长嵌入空载荷",
        ValueError,
        lambda: stego.embed_bytes(load(GRAY_4X2), b""),
    )
    expect_error(
        "定长嵌入非 bytes",
        TypeError,
        lambda: stego.embed_bytes(load(GRAY_4X2), "?"),
    )
    expect_error(
        "定长提取长度 0",
        ValueError,
        lambda: stego.extract_bytes(load(GRAY_4X2), 0),
    )
    expect_error(
        "定长提取超容量",
        ValueError,
        lambda: stego.extract_bytes(load(GRAY_4X4), 3),
    )
    expect_error(
        "定长提取长度非整数",
        TypeError,
        lambda: stego.extract_bytes(load(GRAY_4X2), 1.0),
    )


def test_negative() -> None:
    print("\n== 负向用例 ==")
    expect_error(
        "4×4 嵌入 AbCd", ValueError, lambda: stego.embed_text(load(GRAY_4X4), "AbCd")
    )
    expect_error(
        "4×2 嵌入 ?S", ValueError, lambda: stego.embed_text(load(GRAY_4X2), "?S")
    )
    expect_error("空文本", ValueError, lambda: stego.embed_text(load(GRAY_4X2), ""))
    expect_error(
        "未嵌入直接提取", ValueError, lambda: stego.extract_text(load(GRAY_256))
    )
    expect_error(
        "未嵌入小图提取", ValueError, lambda: stego.extract_text(load(GRAY_4X2))
    )
    expect_error("text 非字符串", TypeError, lambda: stego.embed_text(load(GRAY_4X2), None))

    img = load(GRAY_256)
    indices = list(stego.iter_usable_indices(img))
    check("可用索引数量", len(indices) == img.usable_channels)
    check("索引不越界", max(indices) < len(img.pixels))


def main() -> int:
    test_capacity()
    test_length_header()
    test_roundtrip()
    test_fixed_mode()
    test_negative()

    print("\n" + "-" * 60)
    if failures:
        print(f"自测未通过：{len(failures)} 项")
        for name in failures:
            print(f"  - {name}")
        return 1
    print("自测全部通过。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
