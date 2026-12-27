import os, sys
sys.path.insert(0, os.path.abspath("."))
from src.bmp_io import read_bmp, save_bmp
from src.stego import embed_text

# 载荷固定为 1840 字节（14720 bit），与报告第 8、10 节的实验口径一致
PAYLOAD_BYTES = 1840
raw = ("LSB stego test 20241218 信息隐藏实验。\n" * 40).encode("utf-8")
raw = raw[:PAYLOAD_BYTES].decode("utf-8", "ignore").encode("utf-8").ljust(PAYLOAD_BYTES, b".")
TEXT = raw.decode("utf-8")
OUT = "images/output"
os.makedirs(OUT, exist_ok=True)

img = read_bmp("images/originals/gray8/gray_test2.bmp")
embed_text(img, TEXT, 1)
save_bmp(img, f"{OUT}/gray_256_stego.bmp")

with open(f"{OUT}/plain.txt", "wb") as f:
    f.write(raw)

print("stego saved, bytes =", len(raw))
