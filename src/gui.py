#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""实验界面（负责人：成员 C）。

当前为组长准备的骨架版：
- 布局与讲义第 21 页一致：原图 / 载密图 / 最大容量 / 输入框 / 提取框 / 四个功能入口；
- 读取与显示已可用；
- 嵌入、提取调用 src/stego.py，待组长 A 实现后自动生效。

成员 C 的任务：接管本文件，完善布局、长度控制、异常提示与交互细节。
"""

from __future__ import annotations

import copy
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from . import stego
from .bmp_io import BMPImage, read_bmp, save_bmp

CANVAS_SIZE = 520
FONT = ("Microsoft YaHei UI", 10)


class LSBApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("LSB 信息隐藏实验")
        self.geometry("1160x840")
        self.minsize(1000, 720)

        self.original: BMPImage | None = None
        self.stego_img: BMPImage | None = None

        self._build_ui()
        self._update_counter()

    # ---------------- 界面 ----------------
    def _build_ui(self) -> None:
        toolbar = ttk.Frame(self)
        toolbar.pack(fill="x", padx=10, pady=8)

        ttk.Button(toolbar, text="读取图片", command=self.on_open).pack(side="left", padx=4)
        ttk.Button(toolbar, text="存储图片", command=self.on_save).pack(side="left", padx=4)
        self.btn_embed = ttk.Button(toolbar, text="嵌入", command=self.on_embed)
        self.btn_embed.pack(side="left", padx=4)
        ttk.Button(toolbar, text="提取", command=self.on_extract).pack(side="left", padx=4)

        self.info_var = tk.StringVar(value="尚未读取图片")
        ttk.Label(toolbar, textvariable=self.info_var, font=FONT).pack(side="left", padx=16)

        images = ttk.Frame(self)
        images.pack(fill="both", expand=True, padx=10)

        left_frame = ttk.LabelFrame(images, text="原图")
        left_frame.pack(side="left", fill="both", expand=True, padx=(0, 5))
        right_frame = ttk.LabelFrame(images, text="嵌入信息后的图")
        right_frame.pack(side="left", fill="both", expand=True, padx=(5, 0))

        self.canvas_left = tk.Canvas(
            left_frame, width=CANVAS_SIZE, height=CANVAS_SIZE,
            bg="#f2f2f2", highlightthickness=0,
        )
        self.canvas_left.pack(padx=5, pady=5)
        self.canvas_right = tk.Canvas(
            right_frame, width=CANVAS_SIZE, height=CANVAS_SIZE,
            bg="#f2f2f2", highlightthickness=0,
        )
        self.canvas_right.pack(padx=5, pady=5)

        bottom = ttk.Frame(self)
        bottom.pack(fill="both", padx=10, pady=8)

        input_frame = ttk.LabelFrame(bottom, text="要嵌入的信息")
        input_frame.pack(side="left", fill="both", expand=True, padx=(0, 5))
        self.text_input = tk.Text(input_frame, height=6, wrap="word", font=FONT)
        self.text_input.pack(fill="both", expand=True, padx=5, pady=5)
        self.text_input.bind("<KeyRelease>", lambda _event: self._update_counter())
        self.counter_label = ttk.Label(input_frame, text="已输入 0 字节 / 上限 0 字节")
        self.counter_label.pack(anchor="w", padx=5, pady=(0, 5))

        output_frame = ttk.LabelFrame(bottom, text="提取出的信息")
        output_frame.pack(side="left", fill="both", expand=True, padx=(5, 0))
        self.text_output = tk.Text(
            output_frame, height=6, wrap="word", font=FONT, state="disabled",
        )
        self.text_output.pack(fill="both", expand=True, padx=5, pady=5)

        self.status_var = tk.StringVar(value="就绪：请先读取一张 BMP 图片")
        ttk.Label(
            self, textvariable=self.status_var, relief="sunken",
            anchor="w", padding=(6, 3),
        ).pack(fill="x", side="bottom")

    # ---------------- 图片渲染 ----------------
    def _render(self, canvas: tk.Canvas, img: BMPImage) -> None:
        canvas.delete("all")
        width, height = img.width, img.abs_height
        pixels = img.pixels
        rows: list[tuple[str, ...]] = []

        if img.bit_count == 24:
            for y in range(height):
                src_y = height - 1 - y if img.height > 0 else y
                base = src_y * img.row_size
                row = []
                for x in range(width):
                    i = base + x * 3
                    b, g, r = pixels[i], pixels[i + 1], pixels[i + 2]
                    row.append(f"#{r:02x}{g:02x}{b:02x}")
                rows.append(tuple(row))
        else:
            palette = img.palette
            entries = len(palette) // 4
            for y in range(height):
                src_y = height - 1 - y if img.height > 0 else y
                base = src_y * img.row_size
                row = []
                for x in range(width):
                    index = pixels[base + x]
                    p = index * 4
                    if p + 2 >= len(palette):
                        row.append("#000000")
                    else:
                        b, g, r = palette[p], palette[p + 1], palette[p + 2]
                        row.append(f"#{r:02x}{g:02x}{b:02x}")
                rows.append(tuple(row))

        photo = tk.PhotoImage(width=width, height=height)
        photo.put(tuple(rows), (0, 0))

        step = max(1, (max(width, height) + CANVAS_SIZE - 1) // CANVAS_SIZE)
        if step > 1:
            photo = photo.subsample(step)

        canvas.image = photo  # 保持引用，防止被回收
        canvas.create_image(0, 0, anchor="nw", image=photo)

    # ---------------- 状态更新 ----------------
    def _update_info(self, path: str) -> None:
        if self.original is None:
            return
        capacity = stego.max_capacity_bytes(self.original)
        self.info_var.set(
            f"{self.original.kind} | {self.original.width}×{self.original.abs_height}"
            f" | 最大可嵌入 {capacity} 字节"
        )
        self.status_var.set(f"已读取：{path}")

    def _update_counter(self) -> None:
        text = self.text_input.get("1.0", "end-1c")
        used = len(text.encode("utf-8"))
        capacity = stego.max_capacity_bytes(self.original) if self.original else 0
        self.counter_label.configure(
            text=f"已输入 {used} 字节 / 上限 {capacity} 字节",
            foreground="red" if self.original and used > capacity else "#333333",
        )
        if self.original is None or used == 0 or used > capacity:
            self.btn_embed.state(["disabled"])
        else:
            self.btn_embed.state(["!disabled"])

    # ---------------- 功能入口 ----------------
    def on_open(self) -> None:
        path = filedialog.askopenfilename(
            title="读取 BMP 图片",
            filetypes=[("BMP 图片", "*.bmp"), ("所有文件", "*.*")],
        )
        if not path:
            return
        try:
            img = read_bmp(path)
        except Exception as exc:
            messagebox.showerror("读取失败", str(exc))
            return

        self.original = img
        self.stego_img = None
        self.canvas_right.delete("all")
        self._render(self.canvas_left, img)
        self._update_info(path)
        self._update_counter()

    def on_embed(self) -> None:
        if self.original is None:
            messagebox.showinfo("提示", "请先读取一张 BMP 图片")
            return
        text = self.text_input.get("1.0", "end-1c")
        if not text:
            messagebox.showinfo("提示", "请输入要嵌入的信息")
            return
        try:
            img = copy.deepcopy(self.original)
            stego.embed_text(img, text)
        except NotImplementedError as exc:
            messagebox.showinfo("核心算法待实现", str(exc))
            return
        except ValueError as exc:
            messagebox.showerror("嵌入失败", str(exc))
            return

        self.stego_img = img
        self._render(self.canvas_right, img)
        self.status_var.set(f"嵌入成功：{len(text.encode('utf-8'))} 字节")

    def on_save(self) -> None:
        if self.stego_img is None:
            messagebox.showinfo("提示", "请先完成嵌入，再保存载密图")
            return
        path = filedialog.asksaveasfilename(
            title="保存载密图",
            defaultextension=".bmp",
            initialfile="stego.bmp",
            filetypes=[("BMP 图片", "*.bmp")],
        )
        if not path:
            return
        try:
            save_bmp(self.stego_img, path)
        except Exception as exc:
            messagebox.showerror("保存失败", str(exc))
            return
        self.status_var.set(f"已保存：{path}")

    def on_extract(self) -> None:
        img = self.stego_img or self.original
        if img is None:
            messagebox.showinfo("提示", "请先读取载密图或完成一次嵌入")
            return
        try:
            text = stego.extract_text(img)
        except NotImplementedError as exc:
            messagebox.showinfo("核心算法待实现", str(exc))
            return
        except Exception as exc:
            messagebox.showerror("提取失败", str(exc))
            return

        self.text_output.configure(state="normal")
        self.text_output.delete("1.0", "end")
        self.text_output.insert("1.0", text)
        self.text_output.configure(state="disabled")
        self.status_var.set(f"提取成功：{len(text.encode('utf-8'))} 字节")


def main() -> None:
    app = LSBApp()
    app.mainloop()


if __name__ == "__main__":
    main()
