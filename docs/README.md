# 实验资料索引

本目录存放课程要求、实验计划与任务资料。代码和素材在仓库根目录。

## 课程资料

| 文件 | 说明 | 主要读者 |
|---|---|---|
| `课程资料/课程实验_LSB隐藏_2026.pdf` | 课程实验原始要求：基础功能、四个附加实验、报告要求 | 全员 |
| `课程资料/第二次书面作业_2026.pdf` | 个人书面作业要求，12 月 8 日截止，与实验独立 | 全员 |

> 原始“可供选用的图片.rar”未重复上传，34 张 BMP 已整理到 `images/originals/`，清单见 `images/originals/manifest.csv`。

## 计划与分工

| 文件 | 说明 | 主要读者 |
|---|---|---|
| `实验任务书与四周执行计划.md` | 完整任务清单、技术规格、分步执行指南、四个附加实验操作卡、报告大纲、四周排期 | 全员 |
| `../任务分配单.md` | 三人任务卡、截止日期、验收标准、首次组会议程 | 组长、B、C |
| `../进度跟踪.csv` | 23 条任务的状态跟踪表，每天更新 | 组长 |
| `../README.md` | 项目启动方式、目录结构、接口契约、红线 | 全员 |

## 验收与审查记录

| 文件 | 内容 | 结论 |
|---|---|---|
| `B1_review.md` | `bmp_io.py` 字段偏移审查与边界校验 | 通过 |
| `B2_manifest_check.md` | 34 张素材逐列核对 | 0 不一致 |
| `B4_save_validation.md` | 保存合法性（程序侧 + 画图人工） | 通过 |
| `M2_acceptance.md` | 第二周闭环验收（7 条检查 + T1~T10） | 通过 |

## 按角色阅读顺序

**成员 B（BMP 底层 + JPEG 实验 + 报告技术章节）**

1. `../README.md` 的“接口契约”和“模块归属”
2. `实验任务书与四周执行计划.md` 第 4 节（BMP 技术规格）、第 7 节 E2
3. `../任务分配单.md` 第 2 节
4. `../src/bmp_io.py`、`../images/originals/manifest.csv`、`../tests/smoke_test.py`

**成员 C（界面 + 噪声/剪裁实验 + 报告结果章节）**

1. `../README.md` 的“快速开始”
2. `实验任务书与四周执行计划.md` 第 6 节（分步执行）、第 7 节 E1/E3
3. `../任务分配单.md` 第 3 节
4. `../src/gui.py`、`../tests/测试用例.csv`、`../images/originals/推荐测试集.md`

**组长 A**

1. 全部文档
2. `../进度跟踪.csv` 负责更新
3. `../src/stego.py`、`../src/keyed_stego.py`

## 运行与自测

```powershell
cd LSB-Lab
python tools/check_env.py
python tests/smoke_test.py
python tests/test_stego_core.py
python tests/test_keyed_stego.py
python tests/gui_smoke.py
python run.py
```

## 提交约定

- 提交信息用中文，格式：`模块: 做了什么`，例如 `gui: 完成长度控制`。
- 只改自己负责的文件，跨文件修改先在群里说明。
- 不提交 `__pycache__`、`images/output/` 下的临时结果、`images/_raw/`。
