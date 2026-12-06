# B-1 审查记录：`src/bmp_io.py`

审查人：成员 B　日期：2026-12-06　对应任务：B-1（截止 12.06）
审查对象：组长分发的原始实现（2026-12-03 版，5119 字节）。

## 1. 字段偏移核对（原始代码）

| 部分 | 字段 | 绝对偏移 | 原始实现 | 结论 |
|---|---|---:|---|---|
| 文件头 | bfType | 0 | `data[:2] != b"BM"` | 正确 |
| 文件头 | bfSize | 2 | 未读取，保存时重写 | 可接受 |
| 文件头 | bfOffBits | 10 | `<I`，校验 ≥14+biSize 且 ≤文件长 | 正确 |
| 信息头 | biSize | 14 | `<I`，校验 ≥40 | 正确（但未校验文件剩余长度，见补丁 2） |
| 信息头 | biWidth | 18 | `<i`，校验 >0 | 正确 |
| 信息头 | biHeight | 22 | `<i`，校验 ≠0，保留符号 | 正确 |
| 信息头 | biPlanes | 26 | `<H`，校验 ==1 | 正确 |
| 信息头 | biBitCount | 28 | `<H`，仅 8/24 | 正确 |
| 信息头 | biCompression | 30 | `<I`，必须 0 | 正确 |
| 信息头 | biSizeImage | 34 | 保存时写信息头偏移 20 | 正确 |
| 信息头 | biClrUsed | 46 | 原始未读取 | **缺失，见补丁 1** |

## 2. 发现的问题与补丁

| # | 问题 | 风险 | 补丁 |
|---|---|---|---|
| 1 | 8bpp 调色板只判断 `len(palette) < 4`，未读 `biClrUsed` | 调色板被截断/项数不符时仍能读入，像素偏移错位、显示花屏 | 读 `biClrUsed`（0 按 256 项），严格校验调色板字节数 == 项数×4 |
| 2 | 未校验 `len(data) >= 14 + biSize` | 文件声称 `biSize=200` 但实际很短时，信息头被截断仍继续解析 | 增加文件长度校验，抛「信息头被截断」 |
| 3 | 文件不存在时抛 `FileNotFoundError` | GUI 无法用统一异常类型给出中文提示 | 新增 `BMPError(ValueError)`，包装 `OSError`；原调用方捕获 `ValueError` 仍然兼容 |
| 4 | `save_bmp` 不校验 `BMPImage` 与头部字段一致性 | 误改 `width`/`row_size` 后会写出非法 BMP | 保存前核对宽/高/位深与 `row_size` 公式，不一致拒绝保存 |
| 5 | 非 4 倍数宽度无专门测试 | 行填充虽已按通用公式处理，但缺回归保护 | 保留 `((width*bit_count+31)//32)*4` 逻辑；人工构造 3×2 8bpp 图验证填充字节不被当像素 |

> 未改动：`BMPImage` 全部字段与四个属性（`abs_height`、`channels_per_pixel`、`usable_channels`、`kind`），`read_bmp` / `save_bmp` 签名，以及 A/C 依赖的遍历行为。

## 3. 验证

```powershell
cd lsbtraining-main
python tests/test_bmp_io.py        # B-1 边界测试：15 项
python tests/smoke_test.py         # 组长冒烟测试回归
python tools/check_manifest.py     # B-2：34 张素材清单核对
```

结果：`test_bmp_io.py` **15/15 通过**；`smoke_test.py` **全部通过**；`check_manifest.py` **34/34 一致，0 不一致**。

## 4. 与其它成员的约定

1. `height` 保留 `biHeight` 原值；嵌入/提取用 `abs_height`，显示时正高度按行翻转。
2. 24bpp 通道顺序为 B、G、R；行末填充字节不参与 LSB 嵌入。
3. `BMPError` 继承 `ValueError`，C 的异常提示可直接 `except ValueError`。
