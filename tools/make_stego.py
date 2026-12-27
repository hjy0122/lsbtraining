import os, sys
sys.path.insert(0, os.path.abspath("."))
from src.bmp_io import read_bmp, save_bmp
from src.stego import embed_text

TEXT = ("LSB stego test 20241218 信息隐藏实验。\n" * 40)
OUT = "images/output"
os.makedirs(OUT, exist_ok=True)

img = read_bmp("images/originals/gray_256.bmp")
embed_text(img, TEXT, 1)
save_bmp(img, f"{OUT}/gray_256_stego.bmp")

with open(f"{OUT}/plain.txt", "wb") as f:
    f.write(TEXT.encode("utf-8"))

print("stego saved, bytes =", len(TEXT.encode("utf-8")))