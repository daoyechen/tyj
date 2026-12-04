# 08_tools · 工具

> 项目级可执行入口。**一个脚本干一件事，参数写清楚，别做交互式。**

## 现状

空目录。

## 计划中的工具

| 脚本 | 干什么 | 何时建 |
|---|---|---|
| `check_contracts.py` | 检查 `TY`／`TYB` 表头与字段是否合 `03_spec` | 建 `TYB` 时 |
| `build_index.py` | 总装数据 → 页面数据 | 有总装数据后 |
| `gen_progress.py` | 台账 → 进度表，回写 `README.md` 的进度块 | 台账有 10 行以上时 |

通用脚本（`text_diff.py`、`verify_sha256.py`、`probe_doc.py`）直接用 `classic-edition-collation` 技能里的，不复制进来。

## 纪律

- 脚本只读输入、只写指定输出，不顺手改源文件。
- 跑之前先 `--help`；没有 `--help` 的脚本不合格。
- 工具改动后跑一次错误输入反测，不只看正常路径。
