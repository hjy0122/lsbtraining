import os
import struct

os.makedirs("images/originals", exist_ok=True)

def write8(path, w, h, fn):
    row = ((w * 8 + 31) // 32) * 4
    palette = b"".join(bytes([i, i, i, 0]) for i in range(256))
    off = 14 + 40 + 1024
    size = off + row * h
    fh = bytearray(14)
    fh[0:2] = b"BM"
    struct.pack_into("<I", fh, 2, size)
    struct.pack_into("<I", fh, 10, off)
    ih = bytearray(40)
    struct.pack_into("<I", ih, 0, 40)
    struct.pack_into("<i", ih, 4, w)
    struct.pack_into("<i", ih, 8, h)
    struct.pack_into("<H", ih, 12, 1)
    struct.pack_into("<H", ih, 14, 8)
    struct.pack_into("<I", ih, 20, row * h)
    struct.pack_into("<I", ih, 32, 256)
    px = bytearray()
    for y in range(h):
        line = bytearray()
        for x in range(w):
            line.append(fn(x, y))
        line += b"\x00" * (row - w)
        px += line
    with open(path, "wb") as f:
        f.write(fh + ih + palette + px)

def write24(path, w, h, fn):
    row = ((w * 24 + 31) // 32) * 4
    off = 54
    size = off + row * h
    fh = bytearray(14)
    fh[0:2] = b"BM"
    struct.pack_into("<I", fh, 2, size)
    struct.pack_into("<I", fh, 10, off)
    ih = bytearray(40)
    struct.pack_into("<I", ih, 0, 40)
    struct.pack_into("<i", ih, 4, w)
    struct.pack_into("<i", ih, 8, h)
    struct.pack_into("<H", ih, 12, 1)
    struct.pack_into("<H", ih, 14, 24)
    struct.pack_into("<I", ih, 20, row * h)
    px = bytearray()
    for y in range(h):
        line = bytearray()
        for x in range(w):
            r, g, b = fn(x, y)
            line += bytes([b, g, r])
        line += b"\x00" * (row - w * 3)
        px += line
    with open(path, "wb") as f:
        f.write(fh + ih + px)

write8("images/originals/gray_4x2.bmp", 4, 2, lambda x, y: (x * 40 + y * 20) % 256)
write8("images/originals/gray_4x4.bmp", 4, 4, lambda x, y: (x * 30 + y * 15) % 256)
write8("images/originals/gray_256.bmp", 256, 256, lambda x, y: (x + y) % 256)
write24("images/originals/color_256.bmp", 256, 256, lambda x, y: ((x + y) % 256, (x * 2 + y) % 256, (x + y * 2) % 256))
print("测试图已生成到 images/originals/")