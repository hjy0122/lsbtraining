import os, sys, csv, struct

sys.path.insert(0, os.path.abspath("."))
from src.bmp_io import read_bmp, save_bmp
from src.stego import max_capacity_bytes, iter_usable_indices
from experiments.common import rgb_rows, write_bmp24, crop_same_format, nearest_resize, save_side_by_side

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

def measure(name, path, group):
    img = read_bmp(path)
    got = extract_forced(img, L)
    first_bit = find_first_error_bit(plain_bytes, got)
    first_byte = first_bit // 8 if first_bit >= 0 else -1
    ratio, ber = calc_metrics(plain_bytes, got)
    read = readability(plain_bytes, got)

    note = "ok"
    if struct.unpack_from("<I", img.file_header, 6)[0] == 0:
        note = "24位另存后长度字段为0，按原长度强制读取"
    row = [group, name, first_bit, first_byte, ratio, ber, read, note]
    print(*row)
    return row

src = read_bmp(STEGO)
rows_rgb = rgb_rows(src)
w, h = len(rows_rgb[0]), len(rows_rgb)
result_rows = []

# 组一：保持原 8 位格式裁行（对照：只看几何裁剪本身的影响）
for name, drop in (("del_first_row", "top"), ("del_last_row", "bottom")):
    path = f"{OUT}/gray_256_{name}_8bit.bmp"
    save_bmp(crop_same_format(src, drop), path)
    result_rows.append(measure(name, path, "8位原格式"))

# 组二：一律另存为 24 位 BMP 后裁行 / 缩放
variants = {
    "del_first_row": rows_rgb[1:],
    "del_last_row": rows_rgb[:-1],
    "scale90_24bit": nearest_resize(rows_rgb, int(w * 0.9), int(h * 0.9)),
}
for name, vrows in variants.items():
    path = f"{OUT}/gray_256_{name}_24bit.bmp"
    write_bmp24(path, vrows)
    result_rows.append(measure(name, path, "24位另存"))
    save_side_by_side(f"{FIG}/E3_{name}.png", [rows_rgb, vrows])

with open(f"{OUT}/crop_results.csv", "w", newline="", encoding="utf-8") as f:
    wri = csv.writer(f)
    wri.writerow(["group", "name", "first_error_bit", "first_error_byte",
                  "correct_ratio", "ber", "readability", "note"])
    wri.writerows(result_rows)
print("crop_results.csv 与 E3_*.png 已更新")
