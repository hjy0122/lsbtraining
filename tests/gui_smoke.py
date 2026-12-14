#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""界面冒烟测试：创建窗口、渲染两类图片，并走通界面闭环。

覆盖：
1. 两类 BMP 的像素渲染（8bpp 查调色板、24bpp 按 B/G/R）；
2. 读取图片后的信息栏与容量显示；
3. 4×2 嵌“?”、4×4 嵌“?S”的界面闭环（嵌入→提取）；
4. 4×4 嵌“AbCd”被长度控制拦截（按钮禁用 + 红色提示）；
5. 保存载密图→重新打开→提取一致。

文件对话框用猴子补丁替换，不进入事件循环。运行：
    python tests/gui_smoke.py
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import src.gui as gui  # noqa: E402
from src.bmp_io import read_bmp  # noqa: E402
from src.gui import App, bmp_to_photo  # noqa: E402
from src.stego import extract_text, max_capacity_bytes  # noqa: E402

failures: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(f"[{'通过' if ok else '失败'}] {name}" + (f"：{detail}" if detail else ""))
    if not ok:
        failures.append(name)


def choose_file(app: App, rel: str) -> None:
    """替换文件对话框，走真实的 read_image 流程。rel 可为项目相对或绝对路径。"""
    path = Path(rel)
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    original = gui.filedialog.askopenfilename
    gui.filedialog.askopenfilename = lambda **kwargs: str(path)
    try:
        app.read_image()
    finally:
        gui.filedialog.askopenfilename = original


def type_text(app: App, text: str) -> None:
    app.text_input.delete("1.0", "end")
    app.text_input.insert("1.0", text)
    app.on_text_changed()


def main() -> int:
    app = App()
    app.withdraw()
    try:
        # 0. 未读图直接操作：必须有明确提示而不是崩溃
        app.embed()
        check("未读图点嵌入有提示", "请先读取图片" in app.status_var.get(), app.status_var.get())
        app.extract()
        check("未读图点提取有提示", "请先读取图片" in app.status_var.get(), app.status_var.get())
        app.save_image()
        check("未生成载密图点保存有提示", "请先嵌入" in app.status_var.get(), app.status_var.get())

        # 1. 渲染：4×2 灰度、256 灰度、256/512 真彩
        for rel in [
            "images/originals/gray8/gray_4x2.bmp",
            "images/originals/gray8/gray_test2.bmp",
            "images/originals/color24/color_test2.bmp",
            "images/originals/color24/color_lena.bmp",
        ]:
            img = read_bmp(PROJECT_ROOT / rel)
            photo = bmp_to_photo(img)
            app.update()
            size_ok = photo.width() == img.width and photo.height() == img.abs_height
            check(f"渲染 {rel}", size_ok, f"{img.width}×{img.abs_height}")

        # 2. 非 BMP 文件：提示读取失败且不崩溃
        choose_file(app, "docs/课程资料/课程实验_LSB隐藏_2026.pdf")
        app.update()
        check("读取非 BMP 有提示", "读取失败" in app.status_var.get(), app.status_var.get())

        # 3. 读取 512 真彩图后的信息栏与容量
        choose_file(app, "images/originals/color24/color_lena.bmp")
        app.update()
        info = app.info_var.get()
        check(
            "信息栏显示 512 真彩容量",
            "98304" in info and "24位真彩" in info,
            info,
        )

        # 3. 界面闭环：4×2 嵌入 ? 再提取
        choose_file(app, "images/originals/gray8/gray_4x2.bmp")
        type_text(app, "?")
        check("4×2 输入 ? 后嵌入按钮可用", not app.embed_btn.instate(["disabled"]))
        app.embed()
        app.update()
        check("4×2 生成载密图", app.stego_img is not None)
        app.extract()
        app.update()
        check("4×2 界面提取", app.result_text.get("1.0", "end-1c") == "?")

        # 4. 保存→重新打开→提取
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "no_such_dir" / "gui_stego.bmp"
            original = gui.filedialog.asksaveasfilename
            gui.filedialog.asksaveasfilename = lambda **kwargs: str(bad)
            try:
                app.save_image()
            finally:
                gui.filedialog.asksaveasfilename = original
            check("保存到不存在目录有提示", "保存失败" in app.status_var.get(), app.status_var.get())

            out = Path(tmp) / "gui_stego.bmp"
            original = gui.filedialog.asksaveasfilename
            gui.filedialog.asksaveasfilename = lambda **kwargs: str(out)
            try:
                app.save_image()
            finally:
                gui.filedialog.asksaveasfilename = original
            check("界面保存载密图", out.exists(), app.status_var.get())
            check("保存文件可重新提取", extract_text(read_bmp(out)) == "?")
            choose_file(app, str(out))
            app.update()
            app.extract()
            app.update()
            check("重开载密图后界面提取", app.result_text.get("1.0", "end-1c") == "?")

        # 5. 4×4 嵌 ?S 通过
        choose_file(app, "images/originals/gray8/gray_4x4.bmp")
        type_text(app, "?S")
        check("4×4 输入 ?S 后嵌入按钮可用", not app.embed_btn.instate(["disabled"]))
        app.embed()
        app.extract()
        app.update()
        check("4×4 界面提取", app.result_text.get("1.0", "end-1c") == "?S")

        # 6. 4×4 嵌 AbCd 被拦截
        choose_file(app, "images/originals/gray8/gray_4x4.bmp")
        type_text(app, "AbCd")
        check("4×4 输入 AbCd 后嵌入按钮禁用", app.embed_btn.instate(["disabled"]))
        check(
            "4×4 超长提示变红",
            str(app.len_label.cget("foreground")) in ("red", "#ff0000"),
            str(app.len_label.cget("foreground")),
        )
        check("4×4 超长状态栏提示", "容量不足" in app.status_var.get(), app.status_var.get())
        app.embed()
        app.update()
        check("4×4 强行嵌入被拒绝", app.stego_img is None and "嵌入失败" in app.status_var.get())

        # 7. 空文本禁用嵌入
        choose_file(app, "images/originals/gray8/gray_test2.bmp")
        type_text(app, "")
        check("空文本时嵌入按钮禁用", app.embed_btn.instate(["disabled"]))
    except Exception as exc:  # noqa: BLE001 - 冒烟测试需报告实际异常
        check("界面测试异常", False, f"{type(exc).__name__}: {exc}")
    finally:
        app.destroy()

    print("-" * 60)
    if failures:
        print(f"界面冒烟测试未通过：{len(failures)} 项")
        for name in failures:
            print(f"  - {name}")
        return 1
    print("界面冒烟测试通过。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
