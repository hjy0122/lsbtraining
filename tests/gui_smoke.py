#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""界面冒烟测试：创建窗口并渲染两类图片，不进入事件循环。

运行：
    python tests/gui_smoke.py
"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src.bmp_io import read_bmp  # noqa: E402
from src.gui import LSBApp  # noqa: E402


def main() -> int:
    app = LSBApp()
    app.withdraw()
    try:
        for rel in [
            "images/originals/gray8/gray_4x2.bmp",
            "images/originals/color24/color_test2.bmp",
            "images/originals/color24/color_lena.bmp",
        ]:
            img = read_bmp(PROJECT_ROOT / rel)
            app._render(app.canvas_left, img)
            app.update()
            print(f"[通过] 渲染 {rel}：{img.width}×{img.abs_height}")

        # 界面闭环：4×2 嵌入 ? 再提取
        app.original = read_bmp(PROJECT_ROOT / "images/originals/gray8/gray_4x2.bmp")
        app.text_input.insert("1.0", "?")
        app._update_counter()
        app.on_embed()
        app.update()
        app.on_extract()
        app.update()
        extracted = app.text_output.get("1.0", "end-1c")
        if extracted != "?":
            print(f"[失败] 界面闭环提取结果为 {extracted!r}")
            return 1
        print("[通过] 界面闭环：4×2 嵌入并提取 ?")
    except Exception as exc:
        print(f"[失败] 界面测试异常：{type(exc).__name__}: {exc}")
        return 1
    finally:
        app.destroy()
    print("界面冒烟测试通过。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
