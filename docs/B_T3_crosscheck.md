# T-3 真实图用例独立复核记录（成员 B）

> 任务书 T-3 定义：256/512 灰度与真彩，中英文 → 全部一致，保存合法。
> 组长已在 `tests/测试用例.csv` 代 B 补录 T11（512 灰度 `gray_lake.bmp`），
> 本记录为成员 B 的独立复核，不以代补录结果替代验证。

## 复核方法

脚本：`tests/verify_t3_real_images.py`（只用标准库 + 本项目 `src/bmp_io`、`src/stego`，不调用图像处理库）。

每张图执行 5 项检查：
1. `embed_text` 嵌入 UTF-8 文本（方案 A 长度头，写 `bfReserved1+bfReserved2`）；
2. `save_bmp` 保存载密 BMP 到 `images/output/`；
3. **保存合法性**：`bfSize` == 实际文件长度、`biSizeImage` == 像素区长度、`bfOffBits` ≥ 14+biSize+调色板长度、`read_bmp` 成功、像素区长度符合 `row_size × abs(height)`；
4. **重开提取一致**：`extract_text(read_bmp(saved))` 与原文逐字符一致；
5. **LSB 特性**：可用通道变化 ≤ 1、行填充字节未被改动、载密图与原图确有差异。

## 复核结果（8/8 通过）

| 用例 | 图片 | 类型/尺寸 | 文本 | UTF-8 字节 | 结果 |
|---|---|---|---|---|---|
| T3-G256-中文 | `gray_test2.bmp` | 256色灰度 256×256 | 中文 | 36 | 通过 |
| T3-G256-英文 | `gray_test2.bmp` | 256色灰度 256×256 | 英文 | 31 | 通过 |
| T3-G512-中文 | `gray_lake.bmp` | 256色灰度 512×512 | 中文 | 44 | 通过 |
| T3-G512-英文 | `gray_lake.bmp` | 256色灰度 512×512 | 英文 | 40 | 通过 |
| T3-C256-中文 | `color_test2.bmp` | 24位真彩 256×256 | 中英混合 | 42 | 通过 |
| T3-C256-英文 | `color_test2.bmp` | 24位真彩 256×256 | 英文 | 41 | 通过 |
| T3-C512-中文 | `color_lena.bmp` | 24位真彩 512×512 | 中文 | 53 | 通过 |
| T3-C512-英文 | `color_lena.bmp` | 24位真彩 512×512 | 英文 | 41 | 通过 |

运行命令：`python tests/verify_t3_real_images.py`

## 结论

T-3（含 T11 512 灰度真实图）在 256/512 × 灰度/真彩 × 中英文共 8 组用例下全部通过：保存的 BMP 头部字段自洽、可被 `read_bmp` 正常解析、重开提取与原文一致、行填充未被误用、像素变化符合 LSB ±1 特性。与组长的 T11 补录结论一致，T-3 验收通过。

> 说明：本脚本只验证格式合法性与数据一致性；「能被 Windows 画图正常打开」已由 `tests/verify_save_b4.py` 与 `docs/B4_save_validation.md` 在 8bpp 与 24bpp 两类图上人工确认。
