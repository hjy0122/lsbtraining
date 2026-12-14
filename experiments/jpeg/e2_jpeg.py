#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""E2 JPEG 往返实验（负责人：成员 B）。

验证 LSB 嵌入抵抗有损压缩的能力。整条链路分 4 个阶段，其中第 2、3 阶段
必须由人在 Windows「画图」里操作（脚本无法代替 GUI 另存为），因此本脚本
用子命令拆开，每个阶段给明确指引：

    python experiments/jpeg/e2_jpeg.py stage1   # 嵌入 + 保存 stego.bmp + 自检
    python experiments/jpeg/e2_jpeg.py stage2   # 提示：画图另存 JPEG（人工）
    python experiments/jpeg/e2_jpeg.py stage3   # 提示：画图另存 24 位 BMP（人工）
    python experiments/jpeg/e2_jpeg.py stage4   # 提取 + 逐字节比对 + BER

设计要点：
- 用 embed_bytes / extract_bytes 的**定长模式**（16 字节载荷），不依赖长度头；
  因为画图另存 JPEG 会清零 bfReserved，长度头方案在这里失效。
- 必须用 24 位真彩图：JPEG 不支持 8bpp 灰度/调色板 BMP。
- BER = 错误字节数 / 总字节数（任务书 E1 定义，E2 沿用）。

运行：python experiments/jpeg/e2_jpeg.py <stage1|stage2|stage3|stage4|all-check>
"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from src.bmp_io import read_bmp  # noqa: E402
from src.stego import embed_bytes, extract_bytes, max_capacity_bytes  # noqa: E402

# ---- 实验参数（收发双方约定，写死便于复现）----
SOURCE = PROJECT_ROOT / "images/originals/color24/color_test2.bmp"
OUT_DIR = PROJECT_ROOT / "images/output"
STEGO_BMP = OUT_DIR / "e2_stego.bmp"
STEGO_JPG = OUT_DIR / "e2_stego.jpg"
ROUNDTRIP_BMP = OUT_DIR / "e2_stego_roundtrip.bmp"
PAYLOAD = b"LSB-JPEG-2026-G3"  # 恰好 16 字节，纯 ASCII 便于肉眼判读
LENGTH = len(PAYLOAD)
K = 1


def _stage1() -> None:
    """嵌入 16 字节定长载荷，保存 stego.bmp，并立即自检。"""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    img = read_bmp(SOURCE)
    assert img.bit_count == 24, "E2 必须用 24 位真彩图"
    cap = max_capacity_bytes(img, K)
    if LENGTH > cap:
        raise SystemExit(f"容量不足：需 {LENGTH} 字节，仅 {cap} 字节")

    embed_bytes(img, PAYLOAD, K)
    # 用模块保存：注意要调用 save_bmp，这里导入避免顶部重复
    from src.bmp_io import save_bmp  # noqa: PLC0415

    save_bmp(img, STEGO_BMP)

    # 自检：保存后立刻重读提取， BER 必须为 0
    check = extract_bytes(read_bmp(STEGO_BMP), LENGTH, K)
    ber = _ber(PAYLOAD, check)
    print(f"[阶段1] 源图: {SOURCE.name}  {img.width}x{img.abs_height} 24bpp")
    print(f"[阶段1] 载荷({LENGTH}B): {PAYLOAD.decode('ascii')!r}")
    print(f"[阶段1] 已保存: {STEGO_BMP.name}")
    print(f"[阶段1] 自检提取: {check!r}  BER={ber:.2%}  "
          f"{'通过' if ber == 0 else '异常，勿继续'}")


def _stage2() -> None:
    """人工步骤提示：画图另存 JPEG。"""
    print("[阶段2] 请在 Windows 画图里手动完成（脚本无法代替）：")
    print(f"  1. 打开 {STEGO_BMP}")
    print("  2. 文件 → 另存为 → 选择「JPEG 图片(*.jpg,*.jpeg)」")
    print(f"  3. 保存到 {STEGO_JPG}")
    print("  4. 另存时若弹出质量选项，记下质量值；建议再存一份低质量做对比")
    print("  5. 关掉 stego.bmp，重新打开刚存的 stego.jpg 确认能显示")
    print("  完成后运行: python experiments/jpeg/e2_jpeg.py stage3")


def _stage3() -> None:
    """人工步骤提示：画图把 JPEG 另存为 24 位 BMP。"""
    print("[阶段3] 请在 Windows 画图里手动完成：")
    print(f"  1. 打开 {STEGO_JPG}")
    print("  2. 文件 → 另存为 → 选择「BMP 图片(*.bmp)」")
    print("  3. 保存为 24 位位图（若可选，选 24 位，不要 8 位）")
    print(f"  4. 保存到 {ROUNDTRIP_BMP}")
    print("  完成后运行: python experiments/jpeg/e2_jpeg.py stage4")


def _stage4() -> None:
    """从回转 BMP 提取定长载荷，逐字节比对并计算 BER。"""
    if not ROUNDTRIP_BMP.exists():
        raise SystemExit(f"找不到回转文件，请先完成阶段2/3: {ROUNDTRIP_BMP}")

    img = read_bmp(ROUNDTRIP_BMP)
    print(f"[阶段4] 回转图: {ROUNDTRIP_BMP.name}  "
          f"{img.width}x{img.abs_height} {img.bit_count}bpp")
    if img.bit_count != 24:
        print("[阶段4] 警告：不是 24 位图，LSB 通道数变化，提取结果不可靠")

    try:
        got = extract_bytes(img, LENGTH, K)
    except Exception as exc:  # noqa: BLE001
        print(f"[阶段4] 提取异常: {exc}")
        got = b"\x00" * LENGTH

    ber = _ber(PAYLOAD, got)
    diff_pos = [i for i in range(LENGTH) if PAYLOAD[i] != got[i]]
    print(f"[阶段4] 原载荷: {PAYLOAD!r}")
    print(f"[阶段4] 提取到: {got!r}")
    print(f"[阶段4] 可读文本: {got.decode('ascii', errors='replace')!r}")
    print(f"[阶段4] 错误字节: {len(diff_pos)}/{LENGTH}  位置: {diff_pos}")
    print(f"[阶段4] BER = {ber:.2%}")
    print(_verdict(ber))


def _ber(original: bytes, got: bytes) -> float:
    if not original:
        return 0.0
    return sum(a != b for a, b in zip(original, got, strict=True)) / len(original)


def _verdict(ber: float) -> str:
    if ber == 0:
        return "[结论] BER=0，信息完整保留（无压缩或无损路径，检查是否真的经过 JPEG）"
    if ber < 0.1:
        return "[结论] 少量误码，文本部分可读；JPEG 对低位有轻微破坏"
    return ("[结论] BER 高，信息严重损坏——JPEG 的 DCT 量化重写了像素低位，"
            "LSB 抗有损压缩能力弱")


def _all_check() -> None:
    print(f"载荷: {PAYLOAD!r} ({LENGTH}B)  源图: {SOURCE}")
    for p in (STEGO_BMP, STEGO_JPG, ROUNDTRIP_BMP):
        print(f"  {'[有]' if p.exists() else '[缺]'} {p.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    cmds = {
        "stage1": _stage1,
        "stage2": _stage2,
        "stage3": _stage3,
        "stage4": _stage4,
        "check": _all_check,
    }
    if len(sys.argv) != 2 or sys.argv[1] not in cmds:
        raise SystemExit(__doc__)
    cmds[sys.argv[1]]()
