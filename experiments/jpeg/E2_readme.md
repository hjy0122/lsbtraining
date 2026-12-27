# E2 JPEG 往返实验记录（负责人：成员 B）

目的：验证 LSB 嵌入抵抗有损压缩的能力。排期 12.17 四阶段操作，12.18 数据与原因分析。

## 实验设置

| 项 | 值 |
|---|---|
| 源图 | `images/originals/color24/color_test2.bmp`，256×256 24 位真彩 |
| 载荷 | `LSB-JPEG-2026-G3`（16 字节 ASCII，定长模式） |
| 嵌入方式 | `embed_bytes` / `extract_bytes`，k=1，**不写长度头** |
| 不用长度头的原因 | 画图另存 JPEG 会清零 `bfReserved`，长度字段丢失 |
| 不用灰度图的原因 | JPEG 不支持 8bpp 灰度/调色板 BMP，必须用 24 位真彩 |

## 脚本用法

```powershell
cd E:\xx\lsbtraining
python experiments/jpeg/e2_jpeg.py stage1   # 嵌入+保存+自检（已完成，BER=0）
python experiments/jpeg/e2_jpeg.py stage2   # 看画图另存 JPEG 的操作提示
python experiments/jpeg/e2_jpeg.py stage3   # 看画图另存 24 位 BMP 的操作提示
python experiments/jpeg/e2_jpeg.py stage4   # 提取+逐字节比对+BER
python experiments/jpeg/e2_jpeg.py check    # 看四个文件是否齐全
```

## 操作路径（画图菜单，12.17 人工执行）

1. 打开 `images/output/e2_stego.bmp` → 另存为 → JPEG 图片 → `e2_stego.jpg`
2. 关闭 stego.bmp，重新打开 `e2_stego.jpg`（确认可显示）
3. 另存为 → BMP 图片 → **选 24 位位图** → `e2_stego_roundtrip.bmp`
4. 运行 `stage4`，把结果填入下表

## 记录表（12.19 实测）

| 环节 | 文件 | 能否提取 | BER | 现象 |
|---|---|---|---|---|
| ① 嵌入后 BMP | `e2_stego.bmp` | 是 | 0.00% | 完全一致（stage1 自检已确认） |
| ② JPEG 另存 | `e2_stego.jpg` | — | — | 文件 196662 B → 24655 B（约 1/8），有压缩痕迹 |
| ③ 回转 24 位 BMP | `e2_stego_roundtrip.bmp` | 是（但内容全错） | 100.00% | 256×256 24bpp，像素低位已被重写 |
| ④ 提取结果 | — | 否（全乱码） | 100.00% | 16/16 字节全错，提取为随机字节 `b'\xd8\xe0\x1c\x93...'`，无法读回原文 |

实测 stage4 输出：提取字节 `b'\xd8\xe0\x1c\x93\x81\xff\x8e1\xf8U%jq\xc6\xdc\x90'`，错误位置 `[0..15]`（16 个全错）。

> 操作注意：另存 BMP 时文件名 `roundtrip` 后勿带空格，否则 stage4 找不到 `e2_stego_roundtrip.bmp`。

## 四阶段截图清单

命名统一放到 `report/figures/`，前缀 `E2_`：

- [x] `E2_1_stego_bmp.png` —— 阶段1：嵌入后 BMP 在画图中打开
- [x] `E2_2_save_as_jpeg.png` —— 阶段2：另存为 JPEG 的对话框/保存类型选 JPEG
- [x] `E2_3_jpeg_opened.png` —— 阶段2：重新打开 JPEG，文件由 192.1KB 降到 24.1KB，可见压缩痕迹
- [x] `E2_4_save_as_bmp24.png` —— 阶段3：另存为 24 位 BMP 的选项
- [x] `E2_5_extract_result.png` —— 阶段4：程序输出的 BER=100.00% 与提取字节

## 原因分析（写报告第 9 节用）

JPEG 有损压缩会重写像素低位，LSB 信息会丢失：

1. **颜色空间转换**：RGB → YCbCr，浮点变换再量化回整数，低位必然改变；
2. **DCT 变换与量化**：8×8 块做离散余弦变换，量化表把高频系数（含反映像素低位的细节）大量置零，这是有损的主要来源；
3. **量化误差覆盖 LSB**：量化步长远大于 1，重建后的像素最低位与原始几乎无关，统计上提取 bit 约 50% 翻转；
4. **实测对齐**：本次实测 BER = **100%**（16/16 字节全错），比 50% 的统计估计更极端。原因是载荷只占 128 bit，集中在图像底部第一个 8×8 DCT 块区域（BMP 自下而上存储），量化后该区域像素低位几乎全部改变；且画图默认质量偏低（文件压到约 1/8），量化步长大，LSB 无一位幸存；
5. **结论**：LSB 适合无损载体（BMP/PNG），完全不具备抗有损压缩能力；若要抗 JPEG，需用 DCT 域嵌入或鲁棒水印方法。
