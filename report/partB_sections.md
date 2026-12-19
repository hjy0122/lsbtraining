# LSB 信息隐藏实验报告 —— 成员 B 负责章节初稿

> 说明：本文件包含任务书大纲中负责人为成员 B 的章节：第 1~4 节与第 9 节。
> 章节编号与标题严格对齐任务书第 8 节「实验报告大纲」。
> 标 `[待填]` 处需实测数据补齐；标 `[图]` 处引用 `figures/` 下已生成图片。
> 环境：`Python 3.13.14` / Windows / VS Code / tkinter 界面。

---

## 1 实验目的

1. 理解 BMP 文件结构（文件头、信息头、调色板、像素区）与位平面概念，掌握 24 位真彩与 256 色灰度两种图像的数据组织方式。
2. 掌握 LSB（最低有效位）替换的基本原理：把秘密信息写入像素通道的最低位，使像素值变化不超过 1，达到肉眼不可见的效果。
3. 实现一个完整的 LSB 信息隐藏与提取程序，完成「读取 → 识别类型 → 计算容量 → 输入信息 → 嵌入 → 保存 → 重新打开 → 提取」的闭环。
4. 通过噪声、JPEG 压缩、剪裁、带密钥间隔等附加实验，分析 LSB 方案的鲁棒性边界，理解其抗有损压缩能力弱的根本原因。

## 2 实验环境

| 项 | 配置 |
|---|---|
| 操作系统 | Windows 11 |
| 编程语言 | Python 3.13.14（仅标准库，禁用 PIL/OpenCV/numpy 处理载密图） |
| 开发工具 | Visual Studio Code |
| 界面框架 | tkinter（Python 标准库 GUI） |
| 图像素材 | `images/originals/`，共 34 张 BMP（15 张 24 位真彩 + 19 张 8 位灰度） |
| 辅助工具 | Windows「画图」（用于 JPEG 另存与 24 位 BMP 回转）；HxD 十六进制查看器（用于核对 BMP 字段偏移） |
| 版本管理 | GitHub 仓库 `hjy0122/lsbtraining`，分支 `member-b` 提交后由组长合并 |

[待填] 环境截图：`figures/E2_0_env.png`（VS Code 终端 `python tools/check_env.py` 输出 + Python 版本）。

## 3 实验原理

### 3.1 BMP 图像的数据组织

BMP 文件由四部分组成：文件头（14 字节）、信息头（40 字节）、调色板（仅 8bpp 有，256×4=1024 字节）和像素区。[图: `figures/BMP_structure.png`]

- **文件头**关键字段：`bfSize`（文件大小，偏移 2）、`bfOffBits`（像素数据起点，偏移 10）。
- **信息头**关键字段：`biWidth`（偏移 18）、`biHeight`（偏移 22，有符号，正表示自下而上存储）、`biBitCount`（偏移 28，本实验为 8 或 24）、`biCompression`（偏移 30，本实验为 0 不压缩）、`biSizeImage`（偏移 34）。
- **像素区**每行字节数按 4 字节对齐：`row_size = ((width × bit_count + 31) // 32) × 4`。行末填充字节不承载信息，嵌入时必须跳过。

### 3.2 位平面与 LSB 替换

一个字节有 8 个位，从最高位 bit7（权重 128）到最低位 bit0（权重 1）。改动高位会显著改变像素值，改动最低位只影响 1/255 的亮度，人眼不可察觉。[图: `figures/bit_plane.png`]

LSB 替换的做法：把待隐藏信息的每个 bit，依次写入像素通道的最低位。以 24 位真彩图为例，每个像素有 B/G/R 三个通道，每个通道的最低位都能承载 1 bit，故容量为：

```
容量(字节) = 宽 × 高 × 3 ÷ 8
```

8 位灰度图每个像素只有 1 个索引字节，容量为 `宽 × 高 ÷ 8`。实验验证：`4×2` 灰度图容量 1 字节，`4×4` 灰度图容量 2 字节，`512×512` 真彩图容量 98304 字节。

### 3.3 长度方案与定长模式

本项目采用两种载荷长度方案：

- **基础功能**：把载荷字节数写入文件头 `bfReserved1 + bfReserved2`（共 4 字节，小端）。提取时先读长度，再只读对应 bit 数。优点是不占像素容量，小图也能跑满。
- **E2 JPEG 实验**：改用**定长模式**（`embed_bytes` / `extract_bytes`，收发双方约定 16 字节）。原因是「画图」另存 JPEG 时会把 `bfReserved` 清零，长度头丢失，必须靠事先约定长度才能提取。

## 4 数据结构设计

核心数据结构是 `BMPImage`（`src/bmp_io.py`），字段如下：

| 字段 | 类型 | 含义 |
|---|---|---|
| `width` / `height` | int | 图像宽高；`height` 保留符号（正=自下而上） |
| `bit_count` | int | 位深，8 或 24 |
| `row_size` | int | 每行字节数（含 4 字节对齐填充） |
| `off_bits` | int | 像素数据起始偏移 |
| `palette` | bytes | 8bpp 调色板原始字节；24bpp 为空 |
| `pixels` | bytearray | 像素区（含行填充），按文件顺序 |
| `file_header` | bytearray | 14 字节文件头，`bfReserved` 用于存信息长度 |
| `info_header` | bytearray | 40 字节信息头 |

派生属性：`abs_height`（绝对高度）、`channels_per_pixel`（8bpp=1 / 24bpp=3）、`usable_channels`（可承载 LSB 的字节数，不含行填充）、`kind`（类型名）。

设计要点：
1. **原样保留原始字节**：`file_header` / `info_header` / `palette` 均以 bytearray 保存，`save_bmp` 时原样写回，仅重算 `bfSize` 与 `biSizeImage`。
2. **行填充隔离**：`pixels` 保留行填充字节，但 `iter_usable_indices` 遍历时跳过，避免把填充字节当像素嵌入。
3. **异常统一**：所有格式错误抛 `BMPError`（继承 `ValueError`），GUI 可统一捕获提示。

## 9 附加实验二：JPEG

> 完整数据与四阶段截图见 `experiments/jpeg/E2_readme.md`；脚本见 `experiments/jpeg/e2_jpeg.py`。

### 9.1 操作路径

1. 用 `stage1` 把 16 字节定长载荷嵌入 `color_test2.bmp`，保存 `e2_stego.bmp`，自检 BER=0；
2. 画图打开 `e2_stego.bmp` → 另存为 JPEG → `e2_stego.jpg`；
3. 关闭后重新打开 `e2_stego.jpg` → 另存为 **24 位** BMP → `e2_stego_roundtrip.bmp`；
4. 用 `stage4` 按定长模式提取 16 字节，与原载荷逐字节比对，计算 BER。

### 9.2 往返结果

实测（12.19）：

| 环节 | 文件 | 能否提取 | BER | 现象 |
|---|---|---|---|---|
| ① 嵌入后 BMP | `e2_stego.bmp` | 是 | 0.00% | 完全一致 |
| ② JPEG 另存 | `e2_stego.jpg` | — | — | 文件 196662 B → 24655 B（约 1/8），有压缩痕迹 |
| ③ 回转 24 位 BMP | `e2_stego_roundtrip.bmp` | 是（但内容全错） | 100.00% | 256×256 24bpp，像素低位已被重写 |
| ④ 提取结果 | — | 否（全乱码） | 100.00% | 16/16 字节全错，提取为随机字节，无法读回原文 |

定长载荷 `b'LSB-JPEG-2026-G3'` 经 JPEG 往返后提取为 `b'\xd8\xe0\x1c\x93\x81\xff\x8e1\xf8U%jq\xc6\xdc\x90'`，16 个位置全部不符。

四阶段截图（均在 Windows 画图实测截取，存于 `report/figures/`）：

![阶段1：嵌入后载密 BMP](figures/E2_1_stego_bmp.png)

![阶段2：画图另存为 JPEG，保存类型选 JPEG](figures/E2_2_save_as_jpeg.png)

![阶段2：重开 JPEG，画面已可见压缩痕迹，文件由 192.1KB 降到 24.1KB](figures/E2_3_jpeg_opened.png)

![阶段3：JPEG 另存为 24 位 BMP](figures/E2_4_save_as_bmp24.png)

![阶段4：stage4 提取输出，BER=100.00%](figures/E2_5_extract_result.png)

### 9.3 原因分析：LSB 为何扛不住有损压缩

JPEG 是有损压缩，会重写像素低位，导致 LSB 信息丢失：

1. **颜色空间转换**：RGB → YCbCr 涉及浮点运算与取整，最低位必然改变；
2. **DCT 与量化**：8×8 块做离散余弦变换，量化表把代表细节的高频系数（对应像素低位信息）大量置零，这是有损的主要来源；
3. **量化误差覆盖 LSB**：量化步长远大于 1，重建后像素最低位与原始几乎无关，统计上提取 bit 约有一半翻转；
4. **实测结果更极端**：本次 BER = 100%（16/16 字节全错），高于 50% 的统计估计。因为 16 字节载荷仅占 128 bit，集中在图像顶部第一个 8×8 DCT 块附近，量化后该区域像素低位几乎全部改变；且画图默认 JPEG 质量偏低（文件压到约 1/8），量化步长大，LSB 无一位幸存。

**结论**：LSB 适合无损载体（BMP/PNG），完全不具备抗有损压缩能力；若需抗 JPEG，应改用 DCT 域嵌入或鲁棒水印方法。

**操作注意**：画图另存 BMP 时文件名 `roundtrip` 后勿带空格，否则提取脚本找不到 `e2_stego_roundtrip.bmp`。

### 9.4 技术核对备注（通读 A 统稿时确认）

- [ ] BMP 结构图与第 3 节字段偏移表述一致
- [ ] BER 定义与第 8 节噪声实验一致（错误字节数/总字节数）
- [ ] 长度方案与第 6 节「如何存长度」表述一致
- [ ] 图编号与 A 统稿后的全局编号统一
