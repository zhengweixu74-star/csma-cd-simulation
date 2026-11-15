# 三人统一开发环境

本项目由郑炜旭使用 Mac 开发，钟东宇和钟妍使用 Windows 开发。操作系统允许不同，Python 版本、依赖版本和项目运行方式按以下要求统一。

## 1. 固定要求

| 项目 | 统一要求 |
| --- | --- |
| Python | 正式版 CPython 3.14.2，64 位标准版本 |
| Windows | Windows 10/11 的 64 位系统；安装脚本自动匹配 x64 或 arm64，下载所需标准 Python |
| Mac | 使用本机对应架构的 Python 3.14.2；郑炜旭当前为 Apple Silicon arm64 |
| 虚拟环境 | 每人从自己的 Python 创建仓库内 `.venv`，不复制、不上传 `.venv` |
| 项目依赖 | 精确使用根目录 `requirements.txt` 中的全部版本，包括间接依赖 |
| 编辑器 | TRAE、VS Code、PyCharm 等均可；运行和调试必须选择项目 `.venv` 的解释器 |
| 文本 | 源代码、Markdown 和 CSV 使用 UTF-8，仓库文本换行由 `.gitattributes` 统一为 LF |
| 路径 | 使用 `pathlib.Path`，以脚本位置定位项目目录，不写个人电脑的绝对路径 |
| 绘图 | 使用 matplotlib 的 `Agg` 后端导出 PNG；标题、坐标轴及图例统一使用英文和 DejaVu Sans 字体 |
| 新增依赖 | 先更新共同的 `requirements.txt` 并验证两种系统，再由三人同步安装；不单独升级依赖 |

CPython 是本项目使用的 Python 实现。64 位和标准版本是解释器的安装选项。自由线程版本是另一种构建配置，本项目不采用。

虚拟环境是项目独立使用的解释器入口及依赖目录。Mac 与 Windows 的虚拟环境目录结构和安装包不同，因此三人分别创建环境。

`requirements.txt` 是依赖版本的唯一依据；`==` 表示必须安装指定版本。间接依赖是 matplotlib 自身依赖的其他包，也必须固定。

`Agg` 是无需打开图形窗口即可生成图片的绘图后端。DejaVu Sans 是 matplotlib 随附字体。使用英文标签可以避免三人的系统中文字体不同。

`.python-version` 记录 Python 版本，但普通终端不会根据这个文件自动切换解释器；`check_environment.py` 会检查实际版本。

## 2. Mac 安装与运行

郑炜旭的本机 Python 3.14.2 是本项目的版本基准。使用已有标准 Python，在仓库根目录执行安装脚本：

```bash
bash setup_macos.sh
```

脚本检查基础 Python 版本、创建或复用匹配的 `.venv`、安装全部固定依赖，再运行环境检查。Mac 脚本使用本机 `python3.14`，不会自动安装基础 Python。

安装使用预编译包，不在成员电脑上编译依赖。安装失败时保留错误信息，不通过删除版本限制来绕过。

开发完成后使用：

```bash
.venv/bin/python experiments.py
.venv/bin/python plot.py
```

当前两个业务入口仍为代码骨架；环境检查通过不代表仿真已实现。

## 3. Windows 安装与运行

钟东宇和钟妍获得完整项目文件后，**双击仓库根目录的 `setup_windows.cmd`**。也可以在 CMD 中执行：

```bat
setup_windows.cmd
```

无需事先安装 Python 或 `py` 启动器。首次安装需要联网，脚本按以下顺序执行：

1. 根据 Windows 的 x64 或 arm64 架构下载固定版本 uv，并验证下载文件的 SHA-256 摘要。
2. uv 按 `.python-version` 下载标准 CPython 3.14.2，在项目内创建 `.venv`。
3. 按 `requirements.txt` 同步全部依赖，并准备环境检查所需的 pip。
4. 自动运行 `check_environment.py`，只有全部检查通过才显示 `Setup passed`。

uv 是下载 Python 和同步依赖的安装工具，固定为 0.13.8。它保存在 `.tools`，Python 本体也保存在 `.tools/python`；项目运行仍使用 `.venv/Scripts/python.exe`。这两个目录由脚本在每位成员的电脑上分别创建，不加入 Git，不跨系统复制。

脚本使用当前用户权限，运行入口只对本次 PowerShell 进程设置脚本执行策略，不永久修改系统设置。它不需要激活虚拟环境。

重复运行会复用匹配的 `.venv`，重新同步固定依赖并验收。依赖同步会移除虚拟环境中不属于固定清单的额外包，随后准备 pip。

如果已有 `.venv` 来自另一种系统或 Python 版本不匹配，脚本会停止。关闭占用环境的程序后，将旧目录重命名为 `.venv.old`，再运行脚本。脚本不自动删除已有环境。

项目虚拟环境依赖 `.tools/python` 中的 Python 本体，使用期间保留 `.tools`。项目移动到另一个目录后，分别重建 `.venv` 和 `.tools`。

开发完成后使用：

```powershell
.\.venv\Scripts\python.exe experiments.py
.\.venv\Scripts\python.exe plot.py
```

## 4. 编辑器设置

每位成员打开仓库后，将 Python 运行与调试解释器设为：

- Mac：仓库中的 `.venv/bin/python`。
- Windows：仓库中的 `.venv/Scripts/python.exe`。

使用编辑器运行 `check_environment.py`，也必须得到“环境检查通过”。这样可以确认编辑器没有误用系统 Python 或另一个项目的环境。

## 5. 代码中的跨系统约定

路径和 CSV 读写采用如下方式，Mac 与 Windows 共用同一套代码：

```python
import csv
from pathlib import Path

project_dir = Path(__file__).resolve().parent
data_file = project_dir / "data" / "results.csv"

with data_file.open("r", encoding="utf-8", newline="") as file:
    rows = list(csv.DictReader(file))
```

写 CSV 同样使用 `encoding="utf-8", newline=""`，避免系统默认编码和换行方式影响结果。

绘图代码在导入 `pyplot` 前指定后端和字体：

```python
import matplotlib

matplotlib.use("Agg")
matplotlib.rcParams["font.family"] = "DejaVu Sans"

import matplotlib.pyplot as plt
```

三人对比实验时使用同一份代码、相同参数和随机种子。仿真用内部时间步统计时间，不用电脑运行耗时计算信道利用率。

不要求不同系统生成的 PNG 文件逐字节相同。实际仿真数据的一致性需要在算法实现后，使用相同输入在两种系统上核对。

## 6. 环境验收

三人都执行同一份 `check_environment.py`，检查以下内容：

1. Python 实现、精确版本、64 位及标准构建配置。
2. 当前运行环境是否为项目 `.venv`。
3. `requirements.txt` 中每个包的实际安装版本。
4. 安装包之间的依赖要求是否满足。
5. 能否实际绘制一条曲线并导出有效 PNG。
6. 含中文的 UTF-8 CSV 能否正确写入并读回。

检查脚本不生成仿真结果；图片保存在内存，字体缓存使用临时目录。

钟东宇、钟妍完成安装后，各自回传检查脚本的完整终端输出。还要在编辑器内运行一次，确认使用的解释器正确。收到并核对输出后，才能将对应成员标记为“环境验收通过”。

本次验证结果：

| 成员或目标系统 | 当前状态 |
| --- | --- |
| 郑炜旭 / Mac arm64 | 已创建 `.venv`、安装全部固定依赖，环境检查脚本通过 |
| Windows x64 / arm64 安装包 | 使用 pip 的目标平台检查确认：全部固定版本都有可匹配的预编译安装包，依赖解析通过 |
| 安装脚本 | Mac 脚本完整流程通过；Windows 脚本通过 PowerShell 语法检查；自动下载指定 Python 和同步依赖的命令已在 Mac 临时环境验证 |
| 钟东宇 / Windows | 等待本人电脑及编辑器中的检查输出 |
| 钟妍 / Windows | 等待本人电脑及编辑器中的检查输出 |

Windows 的安装包可用性检查不能替代两位成员电脑上的实际验收。

## 7. 依赖更新

需要新增或升级依赖时，先在项目虚拟环境验证，检查 Windows 对应 Python 版本的安装包是否可用，再更新 `requirements.txt` 中的固定版本。

其他成员同步文件后，重新运行各自系统的安装脚本。脚本会安装固定依赖并再次执行环境检查。不要把 `.venv`、`.tools`、本机编辑器配置或缓存加入 Git。

返回 [项目说明](../README.md)。
