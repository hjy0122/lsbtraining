import os, sys, csv, struct
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.abspath("."))
from src.bmp_io import read_bmp
from src.stego import max_capacity_bytes, iter_usable_indices

STEGO = "images/output/gray_256_stego.bmp"
PLAIN = "images/output/plain.txt"
OUT = "images/output"
FIG = "report/figures"
os.makedirs(OUT, exist_ok=True)
os.makedirs(FIG, exist_ok=True)

plain_bytes = open(PLAIN, "rb").read()
L = len(plain_bytes)

def extract_forced(img, nbytes):
    need_bits = nbytes * 8
    bits = []
    for pos in iter_usable_indices(img):
        bits.append(img.pixels[pos] & 1)
        if len(bits) >= need_bits:
            break
    out = bytearray()
    for i in range(0, need_bits, 8):
        b = 0
        for bit in bits[i:i+8]:
            b = (b << 1) | bit
        out.append(b)
    return bytes(out)

def find_first_error_bit(orig, got):
    n = min(len(orig), len(got))
    for i in range(n):
        if orig[i] != got[i]:
            x = orig[i] ^ got[i]
            for j in range(7, -1, -1):
                if (x >> j) & 1:
                    return i * 8 + (7 - j)
    if len(orig) != len(got):
        return n * 8
    return -1  # 完全无错

def calc_metrics(orig, got):
    n = min(len(orig), len(got))
    correct = sum(1 for i in range(n) if orig[i] == got[i])
    ratio = round(correct / max(len(orig), 1), 4)
    diff_bits = 0
    for i in range(n):
        diff_bits += bin(orig[i] ^ got[i]).count("1")
    diff_bits += abs(len(orig) - len(got)) * 8
    ber = round(diff_bits / max(len(orig) * 8, 1), 4)
    return ratio, ber

def readability(orig, got):
    if got == orig:
        return "完全正确"
    text = got.decode("utf-8", errors="replace")
    bad = text.count("\ufffd")
    if bad == 0:
        return "部分可读"
    good = len(text) - bad
    return "部分可读" if good / max(len(text), 1) > 0.7 else "不可读"

# 统一转 RGB 后保存，确保一律为 24 位 BMP
im = Image.open(STEGO).convert("RGB")
w, h = im.size

paths = {}
# 1) 删首行
p1 = f"{OUT}/gray_256_del_first_row_24bit.bmp"
im.crop((0, 1, w, h)).save(p1, "BMP")
paths["del_first_row"] = p1

# 2) 删尾行
p2 = f"{OUT}/gray_256_del_last_row_24bit.bmp"
im.crop((0, 0, w, h - 1)).save(p2, "BMP")
paths["del_last_row"] = p2

# 3) 缩放 90%
p3 = f"{OUT}/gray_256_scale90_24bit.bmp"
im.resize((int(w * 0.9), int(h * 0.9)), Image.NEAREST).save(p3, "BMP")
paths["scale90_24bit"] = p3

rows = []
for name, path in paths.items():
    img = read_bmp(path)
    got = extract_forced(img, L)
    first_bit = find_first_error_bit(plain_bytes, got)
    first_byte = first_bit // 8 if first_bit >= 0 else -1
    ratio, ber = calc_metrics(plain_bytes, got)
    read = readability(plain_bytes, got)

    note = "ok"
    if struct.unpack_from("<I", img.file_header, 6)[0] == 0:
        note = "24位另存后长度字段为0，按原长度强制读取"

    rows.append([name, first_bit, first_byte, ratio, ber, read, note])
    print(name, first_bit, first_byte, ratio, ber, read, note)

    # 保存 E3 对比图
    fig = Image.new("RGB", (w * 2 + 30, h + 50), "white")
    fig.paste(im.resize((w, h)), (10, 40))
    fig.paste(Image.open(path).convert("RGB").resize((w, h)), (w + 20, 40))
    d = ImageDraw.Draw(fig)
    try:
        font = ImageFont.truetype("msyh.ttc", 13)
    except Exception:
        font = ImageFont.load_default()
    d.text((10, 12), f"E3 {name} | 首错位={first_bit} | 正确率={ratio} | BER={ber}",
           fill="black", font=font)
    d.text((10, 28), "原载密图", fill="black", font=font)
    d.text((w + 20, 28), f"处理后（24位）", fill="black", font=font)
    fig.save(f"{FIG}/E3_{name}.png")

with open(f"{OUT}/crop_results.csv", "w", newline="", encoding="utf-8") as f:
    wri = csv.writer(f)
    wri.writerow(["group", "first_error_bit", "first_error_byte",
                  "correct_ratio", "ber", "readability", "note"])
    wri.writerows(rows)
print("crop_results.csv 与 E3_*.png 已更新（24位口径）")