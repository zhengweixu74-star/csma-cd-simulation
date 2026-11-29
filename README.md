# CSMA/CD 退避算法的 AI 优化探索

计算机网络课程设计。使用 Python 模拟 CSMA/CD 的标准二进制指数退避算法，设计基于冲突历史的自适应退避策略，并使用 matplotlib 绘制信道利用率对比曲线。

当前阶段：共享仿真（`simulation.py`）、标准退避（`baseline.py`）、自适应策略（`adaptive.py`）、对比实验（`experiments.py`）和对比曲线绘制（`plot.py`）已实现；`data/results.csv` 已包含 4 种站点数量 × 10 档负载 × 10 组种子的 800 次运行结果，基础检查已全部通过，报告各章节已填写完成。

## 课设要求

- 正确实现标准二进制指数退避规则。
- 覆盖不同站点数量和负载水平。
- 自适应策略根据冲突历史调整退避范围，并说明调整依据。
- 正确计算信道利用率，对比两种算法，并分析利用率与冲突概率的关系。

## 三人分工

比例表示预计工作量。

| 成员 | 比例 | 工作范围 | 交付内容 |
| --- | --- | --- | --- |
| 郑炜旭 | 40% | 信道和站点仿真、发送与冲突检测、标准退避、指标统计、代码整合 | `simulation.py`、`baseline.py`、报告中的仿真模型及标准算法说明 |
| 钟东宇 | 40% | 自适应策略、不同站点数量和负载的对比实验、结果分析 | `adaptive.py`、`experiments.py`、实验数据、报告中的策略及实验分析 |
| 钟妍（考研同学） | 20% | 根据数据绘图、协议原理说明、基础检查、报告合并和排版 | `plot.py`、对比曲线、1～2 页原理说明、检查记录及最终报告排版 |

郑炜旭、钟东宇各自提供完整的技术正文和结果分析。钟妍按约定场景集中完成检查；算法问题由郑炜旭、钟东宇修复。

## 文件结构

```text
csma-cd-simulation/
├── README.md
├── .gitignore
├── .gitattributes      # 跨系统文本换行约定
├── .python-version     # 统一 Python 版本
├── requirements.txt
├── check_environment.py # 三人共用的环境检查
├── setup_windows.cmd   # Windows：双击安装入口
├── setup_windows.ps1   # Windows：下载 Python、同步依赖并验收
├── setup_macos.sh      # Mac：使用标准 Python 安装依赖并验收
├── simulation.py       # 郑炜旭：共享仿真与指标统计
├── baseline.py         # 郑炜旭：标准二进制指数退避
├── adaptive.py         # 钟东宇：自适应退避
├── experiments.py      # 钟东宇：实验执行与数据导出
├── analysis.py         # 钟东宇：分组统计、配对检验与分析图
├── tests/
│   └── test_adaptive.py # 钟东宇：自适应策略单元测试
├── plot.py             # 钟妍：读取数据并绘图
├── data/
│   ├── README.md       # 数据字段和统计口径
│   ├── results.csv     # 逐次运行结果，800 行
│   └── summary.csv     # 按条件分组的均值与标准差
├── figures/            # 对比曲线（utilization_n*.png）和分析图（zd_*.png）
└── docs/
    ├── environment.md  # Mac / Windows 安装与验收要求
    ├── report.md       # 报告结构与各章节负责人
    ├── checks.md       # 基础检查清单与记录
    └── zhongdongyu.md  # 钟东宇工作报告
```

## 环境准备与运行入口

三人统一使用 **正式版 CPython 3.14.2、64 位标准版本**，依赖精确版本以 `requirements.txt` 为准。完整安装、编辑器设置和验收要求见 [统一开发环境](docs/environment.md)。

**Windows：**获得完整项目文件后，双击根目录的 `setup_windows.cmd`。脚本下载所需 Python，在项目内创建 `.venv`，同步固定依赖，并自动运行环境检查。首次运行需要联网。

**Mac：**已安装标准 Python 3.14.2 后，在仓库根目录执行：

```bash
bash setup_macos.sh
```

两种系统都直接调用项目解释器，无需激活环境。每个人分别创建 `.venv`，不复制或上传环境目录。Windows 的 `.tools` 保存安装工具和 Python 本体，也不上传。

实验与数据分析入口：

```bash
.venv/bin/python experiments.py
.venv/bin/python analysis.py
.venv/bin/python plot.py
```

以上为 Mac 命令，Windows 将 `.venv/bin/python` 替换为 `.\.venv\Scripts\python.exe`。`experiments.py` 会生成 `data/results.csv` 和 `data/summary.csv`；`analysis.py` 生成 `figures/zd_*.png` 并打印统计表；`plot.py` 为每种站点数量生成一张对比曲线 `figures/utilization_n{站点数}.png`。

## 仿真与数据约定

共享调用入口为 `simulation.run_simulation`。标准算法和自适应算法使用同一套信道、流量生成和统计逻辑，仅替换退避策略。

- `station_count`：参与仿真的站点数量。
- `load`：每个站点在一个时间步内产生一个新帧的概率，取值为 0～1。两种算法使用相同的流量生成规则。
- `duration_slots`：仿真总时间步数。一个时间步为 51.2 μs 的争用时隙，一帧固定占用 10 个时间步，传播延迟不超过半个时间步，详见 [报告第 3 节](docs/report.md)。
- `seed`：控制随机过程的整数种子。钟东宇在相同实验条件下使用多组种子重复运行。
- `strategy`：使用 `baseline` 或 `adaptive`。`adaptive` 对应 `adaptive.AdaptiveBackoff`，需要无参数构造，并提供与 `baseline.BinaryExponentialBackoff` 相同的两个方法：
  - `on_collision(collisions, rng)`：当前帧第 `collisions` 次连续冲突后调用，返回等待的时间步数，返回 `None` 表示丢弃当前帧。随机数只从传入的 `rng` 取得。
  - `on_success()`：本站点一帧发送成功后调用。
  - 每个站点持有一个独立实例，所以实例可以保存该站点的冲突历史。
- 信道利用率：成功传输占用的时间步数 ÷ 仿真总时间步数。冲突和等待占用的时间不计入成功传输时间。

返回结果与 CSV 的字段保持一致，详见 [实验数据说明](data/README.md)。钟东宇将结果写入 `data/results.csv`，钟妍读取该文件绘图。

建议起始实验采用站点数量 2、5、10、20，并覆盖低、中、高负载。本次实验实际采用归一化输入流量 G = 0.2～5.0 共 10 档、每条件 10 组种子、每仿真 100000 个时间步，参数和结果分析见 [钟东宇工作报告](docs/zhongdongyu.md)。

## 协作流程

1. 郑炜旭、钟东宇明确仿真时间单位、传播延迟、帧发送时长和实验参数。
2. 郑炜旭完成基础仿真和标准算法；钟东宇同时设计自适应退避规则。
3. 钟东宇接入策略，在相同实验条件下运行两种算法并导出数据。
4. 钟妍绘图并完成指定检查；郑炜旭、钟东宇修复所属模块的问题。
5. 郑炜旭、钟东宇提供报告正文，钟妍合并章节并统一格式。

首次提交并推送后，各成员可以克隆仓库开始协作。`main` 用于保存已整合并确认可以运行的版本；初始化提交仅包含文件骨架。

各成员从 `main` 创建个人分支，例如：

```bash
git switch -c zhengweixu-simulation
git switch -c zhongdongyu-adaptive
git switch -c zhongyan-visualization
```

每位成员只执行与自己对应的一条命令，并在开始工作前同步最新的 `main`。完成一项任务后发起 Pull Request，由另一位成员检查后合并。

私有仓库的拥有者需要在 GitHub 的 Settings → Collaborators 中邀请另外两位成员。

## 报告与检查

- [报告结构](docs/report.md)
- [基础检查清单](docs/checks.md)
