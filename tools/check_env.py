#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""实验环境自检脚本。

检查项：
1. Python 版本
2. tkinter 是否可用
3. 是否存在被禁用的图像处理库
4. 关键目录是否可写
5. 关键测试素材是否齐全
"""

import ast
import importlib.util
import platform
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

FORBIDDEN_MODULES = {
    "PIL": "Pillow 图像库",
    "cv2": "OpenCV",
    "skimage": "scikit-image",
    "imageio": "imageio",
}

REQUIRED_ASSETS = [
    "images/originals/gray8/gray_4x2.bmp",
    "images/originals/gray8/gray_4x4.bmp",
    "images/originals/gray8/gray_lake.bmp",
    "images/originals/gray8/gray_test2.bmp",
    "images/originals/color24/color_lena.bmp",
    "images/originals/color24/color_test2.bmp",
]

problems = []
warnings = []


def check(name, ok, detail=""):
    mark = "通过" if ok else "失败"
    print(f"[{mark}] {name}" + (f"：{detail}" if detail else ""))
    if not ok:
        problems.append(f"{name}：{detail}")


def _scan_forbidden_imports(py_file: Path):
    """用 AST 检查真实 import，避免注释/文档字符串误报。"""
    hits = []
    try:
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
    except SyntaxError as exc:
        return [f"{py_file.name}: 语法错误 {exc}"]

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".")[0]
                if root in FORBIDDEN_MODULES:
                    hits.append(f"{py_file.name}: import {alias.name}")
        elif isinstance(node, ast.ImportFrom) and node.module:
            root = node.module.split(".")[0]
            if root in FORBIDDEN_MODULES:
                hits.append(f"{py_file.name}: from {node.module}")
    return hits


def main():
    print("=" * 60)
    print("LSB 实验环境自检")
    print("=" * 60)

    version = sys.version_info
    check(
        "Python 版本",
        version >= (3, 10),
        f"{platform.python_version()}（要求 >= 3.10）",
    )

    try:
        import tkinter

        root = tkinter.Tk()
        root.withdraw()
        root.destroy()
        check("tkinter 可用", True, f"Tk {tkinter.TkVersion}")
    except Exception as exc:
        check("tkinter 可用", False, f"{type(exc).__name__}: {exc}")

    for module, label in FORBIDDEN_MODULES.items():
        found = importlib.util.find_spec(module) is not None
        if found:
            print(f"[提醒] 已安装 {label}（{module}）：项目代码禁止 import，已改为静态扫描 src/")
        else:
            print(f"[通过] 未安装禁用库 {module}")

    hits = []
    src_dir = PROJECT_ROOT / "src"
    if src_dir.is_dir():
        for py_file in src_dir.glob("*.py"):
            hits.extend(_scan_forbidden_imports(py_file))
    check("src/ 未引用禁用图像库", not hits, "；".join(hits) if hits else "未发现")

    if importlib.util.find_spec("numpy") is not None:
        warnings.append("检测到 numpy：允许存在，但禁止用于 BMP 像素处理")

    for rel in ["images/output", "report/figures", "experiments"]:
        path = PROJECT_ROOT / rel
        try:
            path.mkdir(parents=True, exist_ok=True)
            probe = path / ".write_probe"
            probe.write_text("ok", encoding="utf-8")
            probe.unlink()
            check(f"目录可写 {rel}", True)
        except Exception as exc:
            check(f"目录可写 {rel}", False, str(exc))

    print("-" * 60)
    print("关键素材：")
    for rel in REQUIRED_ASSETS:
        path = PROJECT_ROOT / rel
        check(rel, path.is_file(), "存在" if path.is_file() else "缺失")

    if warnings:
        print("-" * 60)
        for item in warnings:
            print(f"[提醒] {item}")

    print("=" * 60)
    if problems:
        print(f"自检未通过，共 {len(problems)} 项问题：")
        for item in problems:
            print(f"  - {item}")
        return 1

    print("自检通过，可以开始分配任务。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
