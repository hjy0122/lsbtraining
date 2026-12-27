import os, sys, csv, random, struct

sys.path.insert(0, os.path.abspath("."))
from src.bmp_io import read_bmp, save_bmp
from src.stego import max_capacity_bytes, iter_usable_indices
from experiments.common import rgb_rows, save_side_by_side, write_png

SEED = 20241218
RATIOS = [0.05, 0.10, 0.20, 0.30]
STEGO = "images/output/gray_256_stego.bmp"
PLAIN = "images/output/plain.txt"
OUT = "images/output"
FIG = "report/figures"
os.makedirs(OUT, exist_ok=True)
os.makedirs(FIG, exist_ok=True)

def read_length(img):
    return struct.unpack_from("<I", img.file_header, 6)[0]

def extract_bytes_tolerant(img, k=1):
    length = read_length(img)
    if length == 0:
        raise ValueError("长度字段为 0，未发现隐藏信息")
    cap = max_capacity_bytes(img, k)
    if length > cap:
        raise ValueError(f"长度字段异常：{length} 超过容量 {cap}")
    need_bits = length * 8
    bits = []
    for pos in iter_usable_indices(img):
        for j in range(k):
            if len(bits) >= need_bits:
                break
            bits.append((img.pixels[pos] >> j) & 1)
        if len(bits) >= need_bits:
            break
    out = bytearray()
    for i in range(0, need_bits, 8):
        byte = 0
        for b in bits[i:i + 8]:
            byte = (byte << 1) | b
        out.append(byte)
    return bytes(out)

def first_error_and_ratio(orig_bytes, got_bytes):
    n = min(len(orig_bytes), len(got_bytes))
    first = next((i for i in range(n) if orig_bytes[i] != got_bytes[i]), n)
    correct = sum(1 for i in range(n) if orig_bytes[i] == got_bytes[i])
    total = max(len(orig_bytes), len(got_bytes), 1)
    ratio = (correct - abs(len(orig_bytes) - len(got_bytes))) / total
    return first, round(max(ratio, 0.0), 4)

def calc_ber(orig_bytes, got_bytes):
    n = min(len(orig_bytes), len(got_bytes))
    diff_bits = 0
    total_bits = max(len(orig_bytes), len(got_bytes), 1) * 8
    for i in range(n):
        x = orig_bytes[i] ^ got_bytes[i]
        diff_bits += bin(x).count("1")
    diff_bits += abs(len(orig_bytes) - len(got_bytes)) * 8
    return round(diff_bits / total_bits, 4)

def readability(orig_bytes, got_bytes):
    if got_bytes == orig_bytes:
        return "完全正确"
    text = got_bytes.decode("utf-8", errors="replace")
    bad = text.count("\ufffd")
    if bad == 0:
        return "部分可读"
    good = len(text) - bad
    if good / max(len(text), 1) > 0.7:
        return "部分可读"
    return "不可读"

def flip_ratio(img, ratio, seed, n_payload_bits):
    positions = list(iter_usable_indices(img))[:n_payload_bits]
    n_flip = int(len(positions) * ratio)
    rng = random.Random(seed)
    for pos in rng.sample(positions, n_flip):
        img.pixels[pos] ^= 0x01
    return n_flip

plain_bytes = open(PLAIN, "rb").read()
n_payload_bits = len(plain_bytes) * 8

orig_rows = rgb_rows(read_bmp(STEGO))
write_png(f"{FIG}/E1_original_stego.png", orig_rows)

rows = []
for r in RATIOS:
    img = read_bmp(STEGO)
    n_flip = flip_ratio(img, r, SEED, n_payload_bits)
    pct = int(r * 100)
    out_bmp = f"{OUT}/gray_256_noise_{pct}pct.bmp"
    save_bmp(img, out_bmp)

    try:
        got_bytes = extract_bytes_tolerant(read_bmp(out_bmp), 1)
        first, ratio = first_error_and_ratio(plain_bytes, got_bytes)
        ber = calc_ber(plain_bytes, got_bytes)
        read = readability(plain_bytes, got_bytes)
        note = "ok"
        got_text = got_bytes.decode("utf-8", errors="replace")
    except Exception as e:
        got_bytes = b""
        first, ratio, ber, read = -1, 0.0, 1.0, "不可读"
        note = f"提取失败:{e}"
        got_text = ""

    preview = got_text.replace("\n", "\\n")[:120]
    rows.append([pct, n_flip, first, ratio, ber, read, note, preview])
    print(pct, n_flip, first, ratio, ber, read, note)

    # 对比图：左为原载密图，右为加噪图（LSB 翻转肉眼不可见，用于对照画质）
    save_side_by_side(f"{FIG}/E1_noise_{pct}pct.png", [orig_rows, rgb_rows(read_bmp(out_bmp))])

with open(f"{OUT}/noise_results.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["ratio_pct", "flipped_bits", "first_error_index",
                "correct_ratio", "ber", "readability", "note", "extracted_preview"])
    w.writerows(rows)
print("noise_results.csv 与 E1_*.png 已更新")
