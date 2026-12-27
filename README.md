# LSB 信息隐藏实验项目

课程实验《LSB 信息隐藏（2026）》的三人小组工程。第一、二周任务已完成并合入主分支，基础功能闭环通过 M2 验收；第三周进行附加实验（E4 密钥方案已完成）、报告与彩排。

## 当前状态

| 项目 | 状态 | 说明 |
|---|---|---|
| 环境自检 | 已完成 | `tools/check_env.py` 全部通过 |
| 素材整理 | 已完成 | 34 张 BMP，含 4×2、4×4、灰度、真彩 |
| 接口冻结 | 已完成 | `src/bmp_io.py`、`src/stego.py` |
| 界面骨架 | 已完成（C-1~C-4） | 双栏显示、信息栏、长度控制、异常提示、四按钮闭环 |
| BMP 读写审查 | 已完成（B-1/B-2/B-3） | 补调色板、截断文件、字段一致性校验，15 项测试通过 |
| 素材清单核对 | 已完成（B-2） | 34 张图逐列比对，0 不一致 |
| 容量计算 | 已完成（A-2） | 已覆盖 8/24 位、k=1/2 与异常参数 |
| 长度头 | 已完成（A-2） | 文件头 bfReserved，保存后可持久化 |
| 嵌入/提取 | 已完成（A-3） | 4×2/4×4/中文/真彩往返测试通过 |
| 定长模式 | 已完成（M2 前置） | `embed_bytes`/`extract_bytes`，供 JPEG 实验使用 |
| 保存合法性 | 已完成（B-4） | `docs/B4_save_validation.md`，画图打开正常 |
| M2 验收 | 已完成（12.14） | `docs/M2_acceptance.md`，7 条检查全部通过 |
| 密钥随机间隔（A-5） | 已完成（12.14） | `src/keyed_stego.py` + 单测 + 三组 max_gap 数据 |
| 四个附加实验 | 已完成 | E1 噪声 `experiments/noise/`、E2 JPEG `experiments/jpeg/`、E3 剪裁 `experiments/crop/`、E4 密钥 `experiments/keyed/`；结果见报告第 8–11 节 |

完整报告见 [report/leader.md](report/leader.md)，演示与验收材料见 [docs/leader_demo.md](docs/leader_demo.md)。运行 `python tools/run_all.py` 一键重建载密图及 E1、E3 的数据与对比图，运行 `python experiments/keyed/e4_keyed.py` 重建 E4 三组数据。

## 快速开始

在 `LSB-Lab` 目录下执行：

```powershell
python tools/check_env.py        # 环境自检
python tests/smoke_test.py       # 素材与读写冒烟测试
python tests/test_bmp_io.py      # BMP 读写边界测试（成员 B）
python tools/check_manifest.py   # 素材清单核对（成员 B）
python tests/test_stego_core.py  # 容量/长度头/嵌入提取/定长模式自测
python tests/gui_smoke.py        # 界面渲染与闭环测试
python tests/test_keyed_stego.py # 密钥随机间隔自测（A-5）
python experiments/keyed/e4_keyed.py  # E4 三组 max_gap 实验，输出 CSV
python tools/run_all.py          # 重建载密图 + E1 噪声 / E3 剪裁数据与对比图
python experiments/jpeg/e2_jpeg.py all-check  # E2 JPEG 四阶段检查（第 2、3 阶段需先在画图中另存）
python tests/verify_save_b4.py   # 保存合法性验证（成员 B）
python run.py                    # 启动程序
```

> 必须在 `LSB-Lab` 目录下运行，否则 `src` 包无法导入。

## 目录结构

```text
LSB-Lab/
├─ run.py                     # 程序入口
├─ src/
│  ├─ bmp_io.py               # BMP 读取/保存（成员 B）
│  ├─ stego.py                # 容量、长度、嵌入/提取（组长 A）
│  ├─ keyed_stego.py          # 带密钥随机间隔（组长 A）
│  └─ gui.py                  # 界面（成员 C）
├─ tools/
│  ├─ check_env.py            # 环境自检
│  ├─ inspect_bmp.py          # BMP 素材检查（纯字节解析）
│  └─ prepare_assets.py       # 素材整理与清单生成
├─ images/
│  ├─ originals/
│  │  ├─ gray8/               # 256 色灰度图
│  │  ├─ color24/             # 24 位真彩图
│  │  ├─ manifest.csv         # 素材清单（尺寸/位深/容量）
│  │  └─ 推荐测试集.md
│  ├─ output/                 # 载密图、加噪图、往返图
│  └─ _raw/                   # 解压中间产物，可删除
├─ experiments/               # 四个附加实验的脚本与结果
├─ tests/
│  ├─ smoke_test.py           # 素材+读写+占位测试
│  ├─ gui_smoke.py            # 界面渲染测试
│  └─ 测试用例.csv            # 手工测试记录表
├─ report/figures/            # 报告截图
├─ 任务分配单.md
├─ 进度跟踪.csv
└─ README.md
```

## 素材说明

素材来自课程“可供选用的图片”，已按类型拆分并统一命名，完整清单见 `images/originals/manifest.csv`。

推荐测试集：

| 用途 | 文件 | 尺寸 | 容量（k=1） |
|---|---|---|---|
| 最小正例 | `gray8/gray_4x2.bmp` | 4×2 | 1 字节 |
| 两字符正例 | `gray8/gray_4x4.bmp` | 4×4 | 2 字节 |
| 小图边界 | `gray8/gray_16x16.bmp` | 16×16 | 32 字节 |
| 灰度标准图 | `gray8/gray_test2.bmp` | 256×256 | 8192 字节 |
| 灰度大图 | `gray8/gray_lake.bmp` | 512×512 | 32768 字节 |
| 真彩标准图 | `color24/color_test2.bmp` | 256×256 | 24576 字节 |
| 真彩大图 | `color24/color_lena.bmp` | 512×512 | 98304 字节 |
| 越界素材 | `color24/color_test14.bmp` | 600×400 | 超出 512 限制，仅做拒绝测试 |

注意：4×2 的容量正好是 1 字节，4×4 正好是 2 字节，所以“4×4 嵌入 AbCd”应当被长度控制拦截。

## 接口契约（已冻结）

```python
# src/bmp_io.py
read_bmp(path) -> BMPImage
save_bmp(img, path) -> None

# src/stego.py
max_capacity_bytes(img, k=1) -> int
write_length_to_header(img, length) -> None
read_length_from_header(img) -> int
iter_usable_indices(img) -> Iterator[int]
embed_text(img, text, k=1) -> None
extract_text(img, k=1) -> str
embed_bytes(img, payload: bytes, k=1) -> None      # 定长模式，不写长度头
extract_bytes(img, length, k=1) -> bytes           # 定长模式，不读长度头

# src/keyed_stego.py
embed_keyed(img, text, key, max_gap=64) -> None
extract_keyed(img, key, max_gap=64) -> str
keyed_capacity_bytes(img, key, max_gap=64) -> int
iter_keyed_indices(img, key, max_gap=64) -> Iterator[int]
```

规则：

1. 只能加函数，不能改已有函数签名。
2. 确需修改，先在群里说明，并同步更新本文件。
3. 所有图像处理必须基于 `img.pixels` 自己按字节完成。

## 模块归属

| 文件 | 负责人 | 说明 |
|---|---|---|
| `src/bmp_io.py` | 成员 B | 已给参考实现，B 负责审查、补校验、测试 |
| `src/stego.py` | 组长 A | 容量已实现；嵌入/提取待 A 完成 |
| `src/keyed_stego.py` | 组长 A | 已实现（A-5），密钥随机间隔嵌入/提取 |
| `src/gui.py` | 成员 C | 骨架已给，C 接管并完善 |
| `tools/` | 组长 A | 前置工具，按需维护 |
| `tests/` | 全员 | 谁修 bug 谁补用例 |

## 红线

- 禁止 `import PIL`、`cv2`、`skimage`、`imageio`。
- 禁止用 numpy 做像素级图像处理。
- 允许：`struct`、`pathlib`、`tkinter`、`random`、`hashlib` 等标准库。
- 界面控件只用于显示，不得用控件自带的图像解码替代自己的 BMP 解析。

`tools/check_env.py` 会静态扫描 `src/` 是否引用禁用库。

## 里程碑

| 时间 | 目标 |
|---|---|
| 12.09 | 读取、显示、类型识别、容量计算全部正确 |
| 12.16 | 嵌入→保存→重开→提取闭环，4×2/4×4 用例通过（M2 已通过） |
| 12.23 | 四个附加实验完成，报告定稿，演示彩排通过（原第四周任务并入） |
| 12.24–12.30 | 机动缓冲：只修问题、补截图，不新增功能 |
| 01.10 前 | 联系助教约定检查 |

## 相关文档

- `../LSB实验任务书与四周执行计划.md`：完整计划、实验操作卡、报告大纲
- `任务分配单.md`：可直接转发给组员的任务卡
- `进度跟踪.csv`：每日更新状态
- `tests/测试用例.csv`：手工测试记录

## 常见问题

| 问题 | 处理 |
|---|---|
| `ModuleNotFoundError: No module named 'src'` | 在 `LSB-Lab` 目录下运行 `python run.py` |
| 点击“提取”提示长度字段为 0 | 该图未嵌入信息，或长度头被其他工具重存时清零 |
| 提示已安装 Pillow | 不影响，但项目代码禁止 import，自检会扫描 |
| 4×2 提示容量不足 | 该图只有 1 字节容量，只能放 1 个 ASCII 字符 |
| 保存后画图打不开 | 检查 `bfSize` 与 `biSizeImage` 是否更新 |
