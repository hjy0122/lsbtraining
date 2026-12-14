#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A-5 带密钥随机间隔 LSB 的自测。

覆盖：
1. 正确密钥往返（灰度/真彩、中文、保存后重开）；
2. 错误密钥、错误 max_gap 无法还原；
3. 三组 max_gap 的容量关系；max_gap=1 退化为连续 LSB；
4. 只修改最低 1 位；长度头写入正确；
5. 负向用例：空密钥/空文本/非法参数/超容量且不改像素；
6. 位置序列确定性：同密钥一致，不同密钥不同。

运行：
    python tests/test_keyed_stego.py
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src import keyed_stego, stego  # noqa: E402
from src.bmp_io import read_bmp, save_bmp  # noqa: E402

GRAY_256 = "images/originals/gray8/gray_test2.bmp"
COLOR_256 = "images/originals/color24/color_test2.bmp"
KEY = "lsb-2026-group3"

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


def wrong_result(img, key: str, max_gap: int):
    """错误密钥提取：返回 (是否报错, 结果或消息)。"""
    try:
        return True, keyed_stego.extract_keyed(img, key, max_gap)
    except ValueError as exc:
        return False, str(exc)


def test_capacity() -> None:
    print("\n== 容量 ==")
    img = load(COLOR_256)
    caps = {
        gap: keyed_stego.keyed_capacity_bytes(img, KEY, gap)
        for gap in (16, 64, 256)
    }
    check("三组 max_gap 容量均大于 0", all(v > 0 for v in caps.values()), caps)
    check(
        "max_gap 越大容量越小",
        caps[16] > caps[64] > caps[256],
        caps,
    )

    gap_one = keyed_stego.keyed_capacity_bytes(img, KEY, 1)
    continuous = stego.max_capacity_bytes(img)
    check("max_gap=1 退化为连续 LSB 容量", gap_one == continuous, f"{gap_one} vs {continuous}")


def test_roundtrip() -> None:
    print("\n== 正确密钥往返 ==")
    cases = [
        (GRAY_256, "信息安全 LSB 密钥随机间隔实验。"),
        (COLOR_256, "Keyed-LSB-" + "x" * 50),
    ]
    for rel, text in cases:
        img = load(rel)
        before = bytes(img.pixels)
        keyed_stego.embed_keyed(img, text, KEY, 64)
        check(f"{rel} 往返", keyed_stego.extract_keyed(img, KEY, 64) == text)
        check(
            f"{rel} 长度头",
            stego.read_length_from_header(img) == len(text.encode("utf-8")),
        )
        diff = [a ^ b for a, b in zip(before, img.pixels) if a != b]
        check(f"{rel} 只改最低 1 位", all(value <= 1 for value in diff), f"最大异或 {max(diff) if diff else 0}")

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "keyed.bmp"
            save_bmp(img, out)
            reloaded = read_bmp(out)
            check(f"{rel} 保存后重开提取", keyed_stego.extract_keyed(reloaded, KEY, 64) == text)

    img = load(GRAY_256)
    text = "三次同密钥结果一致"
    keyed_stego.embed_keyed(img, text, KEY, 32)
    check("同密钥重复提取一致", keyed_stego.extract_keyed(img, KEY, 32) == text)


def test_wrong_key() -> None:
    print("\n== 错误密钥 / 错误参数 ==")
    text = "密钥错误时不应还原"
    img = load(COLOR_256)
    keyed_stego.embed_keyed(img, text, KEY, 64)

    raised, result = wrong_result(img, "wrong-key", 64)
    check(
        "错误密钥无法还原",
        (not raised) or result != text,
        result if not raised else "抛出 ValueError（乱码不可解码）",
    )

    raised, result = wrong_result(img, KEY, 16)
    check(
        "错误 max_gap 无法还原",
        (not raised) or result != text,
        result if not raised else "抛出 ValueError（位置错位）",
    )


def test_positions() -> None:
    print("\n== 位置序列 ==")
    img = load(GRAY_256)
    first = list(keyed_stego.iter_keyed_indices(img, KEY, 64))[:20]
    second = list(keyed_stego.iter_keyed_indices(img, KEY, 64))[:20]
    other = list(keyed_stego.iter_keyed_indices(img, "another-key", 64))[:20]
    check("同密钥位置序列一致", first == second)
    check("不同密钥位置序列不同", first != other)
    check("位置严格递增", all(a < b for a, b in zip(first, first[1:])))
    check("位置不越界", max(first) < len(img.pixels))


def test_negative() -> None:
    print("\n== 负向用例 ==")
    img = load(GRAY_256)
    expect_error("空密钥", ValueError, lambda: keyed_stego.embed_keyed(img, "x", ""))
    expect_error("密钥非字符串", TypeError, lambda: keyed_stego.embed_keyed(img, "x", None))
    expect_error("密钥为整数", TypeError, lambda: keyed_stego.embed_keyed(img, "x", 123))
    expect_error("空文本", ValueError, lambda: keyed_stego.embed_keyed(img, "", KEY))
    expect_error("文本非字符串", TypeError, lambda: keyed_stego.embed_keyed(img, None, KEY))
    expect_error("max_gap=0", ValueError, lambda: keyed_stego.keyed_capacity_bytes(img, KEY, 0))
    expect_error("max_gap=-1", ValueError, lambda: keyed_stego.keyed_capacity_bytes(img, KEY, -1))
    expect_error("max_gap 为浮点", TypeError, lambda: keyed_stego.keyed_capacity_bytes(img, KEY, 1.5))
    expect_error("max_gap 为布尔", TypeError, lambda: keyed_stego.keyed_capacity_bytes(img, KEY, True))
    expect_error("未嵌入直接提取", ValueError, lambda: keyed_stego.extract_keyed(img, KEY))

    capacity = keyed_stego.keyed_capacity_bytes(img, KEY, 64)
    before = bytes(img.pixels)
    expect_error(
        "超容量被拒绝",
        ValueError,
        lambda: keyed_stego.embed_keyed(img, "A" * (capacity + 1), KEY, 64),
    )
    check("超容量拒绝时像素未改动", bytes(img.pixels) == before)


def main() -> int:
    test_capacity()
    test_roundtrip()
    test_wrong_key()
    test_positions()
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
