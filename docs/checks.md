# 基础检查记录

钟妍在仿真实现后，按郑炜旭、钟东宇提供的命令集中完成以下检查。郑炜旭、钟东宇修复所属模块的问题。当前检查均未执行。

| 检查项 | 检查内容 | 状态 | 实际结果 |
| --- | --- | --- | --- |
| 单站点 | 应无站点间冲突；确认帧能成功发送 | 未执行 | 待填写 |
| 多站点低负载 | 确认两种算法可以运行，并记录利用率及冲突统计 | 未执行 | 待填写 |
| 多站点高负载 | 确认产生冲突后执行退避和重传，并记录两种算法结果 | 未执行 | 待填写 |
| 利用率计算 | 用一组小数据核对成功传输时间除以总时间的结果；确认没有计入冲突和等待时间 | 未执行 | 待填写 |
| 标准退避范围 | 根据连续冲突次数核对随机等待值是否符合标准规则 | 未执行 | 待填写 |

## 检查命令（仿真与标准退避部分）

以下为 Mac 命令，Windows 将 `.venv/bin/python` 替换为 `.\.venv\Scripts\python.exe`。`simulation.py` 运行一次仿真，打印结果字段和经验冲突概率。

单站点：`collided_attempts` 应为 0。

```bash
.venv/bin/python simulation.py --stations 1 --load 0.05 --slots 10000
```

多站点低负载、高负载（自适应策略完成后，再加 `--strategy adaptive` 各运行一次）：

```bash
.venv/bin/python simulation.py --stations 10 --load 0.002 --slots 100000
```

```bash
.venv/bin/python simulation.py --stations 10 --load 0.05 --slots 100000
```

利用率计算：1 个站点、`load = 1.0`、25 个时间步时，站点在第 0、10、20 个时间步开始发送 3 帧。第 3 帧只有 5 个时间步落在仿真时长内，所以应得到 `successful_slots = 25`、`transmission_attempts = 3`、`utilization = 1.0`。

```bash
.venv/bin/python simulation.py --stations 1 --load 1.0 --slots 25
```

标准退避范围：每行输出连续冲突次数、实际随机值的最小值和最大值、规则上限。最小值应为 0，最大值应等于规则上限；第 16 次冲突应输出 `None`，表示丢弃该帧。

```bash
.venv/bin/python -c "import random; from baseline import BinaryExponentialBackoff as B, backoff_upper_bound as u; s=B(); r=random.Random(0); [print(n, min(v), max(v), u(n)) for n in (1, 2, 3, 10, 15) for v in [[s.on_collision(n, r) for _ in range(20000)]]]; print(16, s.on_collision(16, r))"
```

每项记录实际参数、运行命令、观察结果。发现问题时交给对应负责人修复，再记录复查结果。
