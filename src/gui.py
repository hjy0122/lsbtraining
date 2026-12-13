import copy
import os
import tkinter as tk
from tkinter import filedialog, ttk
from src.bmp_io import read_bmp, save_bmp, BMPError
from src.stego import max_capacity_bytes, embed_text, extract_text

# 兼容组长代码里的获取高度方法
def get_h(img):
    return getattr(img, 'abs_height', abs(img.height))

def get_kind(img):
    if hasattr(img, 'kind'):
        return img.kind
    return "8 位灰度/索引" if img.bit_count == 8 else "24 位真彩"

def bmp_to_photo(img):
    w = img.width
    h = get_h(img)
    photo = tk.PhotoImage(width=w, height=h)
    rows = []
    for y_disp in range(h):
        y_file = h - 1 - y_disp if img.height > 0 else y_disp
        base = y_file * img.row_size
        row = []
        if img.bit_count == 24:
            for x in range(w):
                off = base + x * 3
                b, g, r = img.pixels[off], img.pixels[off + 1], img.pixels[off + 2]
                row.append(f"#{r:02x}{g:02x}{b:02x}")
        else:
            for x in range(w):
                idx = img.pixels[base + x]
                p = idx * 4
                b, g, r = img.palette[p], img.palette[p + 1], img.palette[p + 2]
                row.append(f"#{r:02x}{g:02x}{b:02x}")
        rows.append("{" + " ".join(row) + "}")
    photo.put(" ".join(rows))
    return photo

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("LSB 信息隐藏实验 —— 256 色灰度 / 24 位真彩 BMP")
        self.geometry("1160x840")
        self.current_path = None
        self.current_img = None
        self.stego_img = None
        self.current_capacity = None

        self.info_var = tk.StringVar(value="尚未读取图片")
        ttk.Label(self, textvariable=self.info_var, font=("Microsoft YaHei UI", 10)).pack(fill="x", padx=10, pady=8)

        mid = ttk.Frame(self)
        mid.pack(fill="both", expand=True, padx=10)
        
        left = ttk.LabelFrame(mid, text="原图")
        left.pack(side="left", fill="both", expand=True, padx=(0, 5))
        right = ttk.LabelFrame(mid, text="载密图")
        right.pack(side="right", fill="both", expand=True, padx=(5, 0))

        self.left_img_label = tk.Label(left, text="原图", bg="#f2f2f2")
        self.left_img_label.pack(fill="both", expand=True, padx=5, pady=5)

        self.right_img_label = tk.Label(right, text="载密图", bg="#f2f2f2")
        self.right_img_label.pack(fill="both", expand=True, padx=5, pady=5)

        input_frame = ttk.LabelFrame(self, text="要嵌入的信息")
        input_frame.pack(fill="x", padx=10, pady=5)
        self.text_input = tk.Text(input_frame, height=5, font=("Microsoft YaHei UI", 10))
        self.text_input.pack(fill="x", padx=5, pady=5)
        self.text_input.bind("<KeyRelease>", self.on_text_changed)

        self.len_label = ttk.Label(input_frame, text="已输入 0 字节 / 上限 0 字节")
        self.len_label.pack(anchor="w", padx=5, pady=(0, 5))

        btn = ttk.Frame(self)
        btn.pack(fill="x", padx=10, pady=5)
        ttk.Button(btn, text="读取图片", command=self.read_image).pack(side="left", padx=4)
        self.embed_btn = ttk.Button(btn, text="嵌入", command=self.embed, state="disabled")
        self.embed_btn.pack(side="left", padx=4)
        ttk.Button(btn, text="存储图片", command=self.save_image).pack(side="left", padx=4)
        ttk.Button(btn, text="提取", command=self.extract).pack(side="left", padx=4)

        output_frame = ttk.LabelFrame(self, text="提取出的信息")
        output_frame.pack(fill="x", padx=10, pady=5)
        self.result_text = tk.Text(output_frame, height=5, font=("Microsoft YaHei UI", 10))
        self.result_text.pack(fill="x", padx=5, pady=5)

        self.status_var = tk.StringVar(value="就绪：请先读取一张 BMP 图片")
        ttk.Label(self, textvariable=self.status_var, relief="sunken", anchor="w", padding=(6, 3)).pack(fill="x", side="bottom")

    def show_status(self, msg, error=False):
        self.status_var.set(msg)
        # ttk 没有直接的 fg 属性，这里简单处理

    def on_text_changed(self, event=None):
        text = self.text_input.get("1.0", "end-1c")
        n = len(text.encode("utf-8"))
        cap = self.current_capacity
        
        if cap is None:
            self.len_label.config(text="未读取图片")
            self.embed_btn.state(["disabled"])
            return

        self.len_label.config(text=f"已输入 {n} 字节 / 上限 {cap} 字节")
        
        if n == 0 or n > cap:
            self.embed_btn.state(["disabled"])
            if n > cap:
                self.len_label.config(foreground="red")
                self.show_status(f"容量不足：需要 {n} 字节，上限 {cap} 字节", error=True)
            else:
                self.len_label.config(foreground="#333333")
        else:
            self.len_label.config(foreground="#333333")
            self.embed_btn.state(["!disabled"])

    def read_image(self):
        path = filedialog.askopenfilename(filetypes=[("BMP 图片", "*.bmp"), ("所有文件", "*.*")])
        if not path: return
        try:
            img = read_bmp(path)
            self.current_path = path
            self.current_img = img
            self.stego_img = None
            self.current_capacity = max_capacity_bytes(img, 1)
            
            kind = get_kind(img)
            w = img.width
            h = get_h(img)
            
            self.info_var.set(f"{kind} | {w}×{h} | 最大可嵌入 {self.current_capacity} 字节")
            
            photo = bmp_to_photo(img)
            self.left_img_label.config(image=photo, text="")
            self.left_img_label.image = photo
            
            self.right_img_label.config(image="", text="载密图")
            self.right_img_label.image = None
            
            self.on_text_changed()
            self.show_status(f"已读取：{path}")
        except Exception as e:
            self.show_status(f"读取失败：{e}", error=True)

    def embed(self):
        if self.current_img is None:
            self.show_status("请先读取图片", error=True)
            return
        text = self.text_input.get("1.0", "end-1c")
        if not text:
            self.show_status("请输入要嵌入的文本", error=True)
            return
        
        try:
            stego = copy.deepcopy(self.current_img)
            embed_text(stego, text, 1)
            self.stego_img = stego
            
            photo = bmp_to_photo(stego)
            self.right_img_label.config(image=photo, text="")
            self.right_img_label.image = photo
            
            self.show_status(f"嵌入成功：{len(text.encode('utf-8'))} 字节")
        except Exception as e:
            self.show_status(f"嵌入失败：{e}", error=True)

    def save_image(self):
        if self.stego_img is None:
            self.show_status("请先嵌入生成载密图", error=True)
            return
        base = os.path.splitext(os.path.basename(self.current_path or "stego"))[0]
        path = filedialog.asksaveasfilename(
            defaultextension=".bmp",
            initialfile=f"{base}_stego.bmp",
            filetypes=[("BMP 图片", "*.bmp")],
        )
        if not path: return
        try:
            save_bmp(self.stego_img, path)
            self.show_status(f"保存成功：{path}")
        except Exception as e:
            self.show_status(f"保存失败：{e}", error=True)

    def extract(self):
        target = self.stego_img if self.stego_img is not None else self.current_img
        if target is None:
            self.show_status("请先读取图片或生成载密图", error=True)
            return
        try:
            text = extract_text(target, 1)
            self.result_text.delete("1.0", "end")
            self.result_text.insert("1.0", text)
            self.show_status("提取成功")
        except Exception as e:
            self.show_status(f"提取失败：{e}", error=True)

def main():
    app = App()
    app.mainloop()
