# 实验数据说明

`results.csv` 使用 UTF-8 编码。一行表示一种算法在一组参数和一个随机种子下运行一次的结果。当前文件包含 800 行数据（4 种站点数量 × 10 档负载 × 10 组种子 × 2 种算法），由 `experiments.py` 生成。

## 字段

| 字段 | 含义 |
| --- | --- |
| `algorithm` | 退避算法名称：`baseline` 或 `adaptive` |
| `station_count` | 仿真站点数量 |
| `load` | 每个站点在一个时间步内产生一个新帧的概率，取值为 0～1 |
| `seed` | 控制随机过程的整数种子 |
| `duration_slots` | 仿真总时间步数 |
| `successful_slots` | 成功传输占用的时间步数 |
| `utilization` | `successful_slots / duration_slots`，以 0～1 的小数保存 |
| `transmission_attempts` | 所有站点实际开始发送的总次数，包含重传 |
| `collided_attempts` | 上述发送尝试中发生冲突的次数 |

## 统计口径

- 两个站点各发起一次发送且发生冲突时，发送尝试增加 2，冲突尝试增加 2。
- 经验冲突概率为 `collided_attempts / transmission_attempts`。没有发送尝试时，冲突概率没有定义，不作为有效概率样本。
- 冲突发送占用的时间和退避等待时间不计入 `successful_slots`。
- 仿真结束时仍在传输的成功帧，只计入落在仿真时长内的时间步；仍在队列或退避中的帧不计入成功传输。两种算法采用相同规则，详见报告第 3.5 节。
- 钟东宇使用相同站点数量、负载和仿真时长对比两种算法，每个条件使用多组种子重复运行。
- 流量生成和退避使用两个独立的随机数生成器。相同 `seed` 下，两种算法得到完全相同的帧到达序列。
- 钟妍绘图时对同一算法、站点数量、负载和仿真时长的多次利用率结果取平均，不把不同实验条件混在一起。
- 负载使用每站点的帧生成概率。站点数量增加时，总输入流量也会增加；报告需要说明这一条件。

## 实验参数

- 站点数量：2、5、10、20。
- 归一化输入流量 `G = station_count × load × 10`：0.2、0.4、0.6、0.8、1.0、1.2、1.5、2.0、3.0、5.0。
- 随机种子：1～10。
- 仿真时长：100000 个时间步。

## summary.csv

`summary.csv` 由 `experiments.py` 生成，按 `algorithm`、`station_count`、`load`、`duration_slots` 分组，每行是一个条件的汇总：

| 字段 | 含义 |
| --- | --- |
| `runs` | 该条件的运行次数（本实验为 10） |
| `mean_utilization` | 信道利用率均值 |
| `std_utilization` | 信道利用率样本标准差 |
| `mean_collision_probability` | 每次运行冲突概率的均值 |
| `mean_transmission_attempts` | 平均发送尝试次数 |
| `mean_collided_attempts` | 平均冲突尝试次数 |

`summary.csv` 只用于核对和报告分析；钟妍绘图仍以 `results.csv` 的逐次数据为准，以便自行选择误差棒或置信区间。
