"""郑炜旭负责：共享信道和站点仿真、冲突检测及指标统计。"""


def run_simulation(
    *,
    station_count: int,
    load: float,
    duration_slots: int,
    seed: int,
    strategy: str,
) -> dict[str, str | int | float]:
    """运行一次仿真，返回 data/README.md 中定义的一行实验结果。

    strategy 为 baseline 或 adaptive。
    当前仅定义共享入口，仿真逻辑由郑炜旭实现。
    """
    # TODO(郑炜旭)：明确时间步、传播延迟、帧发送时长及站点状态。
    # TODO(郑炜旭)：实现流量生成、信道监听、冲突检测、退避和重传。
    # TODO(郑炜旭)：连接标准策略与自适应策略，统计成功传输时间及冲突。
    raise NotImplementedError("共享仿真尚未实现，由郑炜旭完成。")
