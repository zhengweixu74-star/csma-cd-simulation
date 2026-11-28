"""郑炜旭负责：共享信道和站点仿真、冲突检测及指标统计。

仿真模型（报告第 3 节给出完整说明）：

- 时间步：一个争用时隙，对应 10 Mbps 以太网的 512 比特时间（51.2 μs）。
  站点只在时间步开始时监听信道并开始发送。
- 传播延迟：假设最大单程传播延迟不超过半个时间步。站点开始发送后，
  其他站点在下一个时间步开始前都能监听到信道忙；两个以上站点在同一时间步
  开始发送时，冲突在该时间步内被检测到。
- 帧发送时长：每帧固定占用 FRAME_SLOTS 个时间步。
- 冲突：发生冲突的站点检测到冲突后停止发送并发送阻塞信号，信道被占用 1 个时间步，
  随后每个冲突站点调用退避策略决定等待时间。
- 流量：每个时间步，每个站点以概率 load 产生一个新帧，放入该站点的无限长 FIFO 队列。
- 监听方式：1-坚持。站点有帧且退避等待结束后，信道空闲则立即发送；
  信道忙则持续监听，信道转为空闲的第一个时间步立即发送。

退避策略接口：每个站点持有一个策略实例，实例需提供两个方法：

- on_collision(collisions, rng) -> int | None：当前帧发生第 collisions 次连续冲突后
  调用。返回等待的时间步数 k（站点在 k 个时间步后重新监听）；返回 None 表示丢弃当前帧。
  rng 是退避专用的 random.Random，策略的随机数只从 rng 取得。
- on_success() -> None：当前站点的一帧发送成功后调用。

strategy 为 baseline 时使用 baseline.BinaryExponentialBackoff，
为 adaptive 时使用 adaptive.AdaptiveBackoff（由钟东宇实现，无参数构造）。
"""

import argparse
import random

from baseline import BinaryExponentialBackoff

FRAME_SLOTS = 10  # 一帧占用 10 个时间步，即 10 Mbps 下 640 字节。


class _Station:
    def __init__(self, strategy) -> None:
        self.strategy = strategy
        self.queue = 0  # 等待发送的帧数，包含正在退避的当前帧。
        self.collisions = 0  # 当前帧的连续冲突次数。
        self.ready_slot = 0  # 退避结束后允许重新监听信道的时间步。


def _strategy_class(strategy: str):
    if strategy == "baseline":
        return BinaryExponentialBackoff
    if strategy == "adaptive":
        from adaptive import AdaptiveBackoff

        return AdaptiveBackoff
    raise ValueError(f"strategy 只能是 baseline 或 adaptive，收到：{strategy!r}")


def run_simulation(
    *,
    station_count: int,
    load: float,
    duration_slots: int,
    seed: int,
    strategy: str,
) -> dict[str, str | int | float]:
    """运行一次仿真，返回 data/README.md 中定义的一行实验结果。"""
    if station_count < 1:
        raise ValueError("station_count 至少为 1。")
    if not 0 <= load <= 1:
        raise ValueError("load 取值为 0～1。")
    if duration_slots < 1:
        raise ValueError("duration_slots 至少为 1。")
    strategy_class = _strategy_class(strategy)

    # 流量和退避使用两个独立的随机数生成器。每个时间步都为每个站点抽取一次流量随机数，
    # 所以相同 seed 下两种策略得到完全相同的帧到达序列。
    traffic_rng = random.Random(f"traffic-{seed}")
    backoff_rng = random.Random(f"backoff-{seed}")
    stations = [_Station(strategy_class()) for _ in range(station_count)]

    successful_slots = 0
    transmission_attempts = 0
    collided_attempts = 0
    busy_slots_left = 0  # 正在进行的成功传输还要占用的时间步数。

    for slot in range(duration_slots):
        for station in stations:
            if traffic_rng.random() < load:
                station.queue += 1

        if busy_slots_left:
            successful_slots += 1
            busy_slots_left -= 1
            continue

        senders = [s for s in stations if s.queue and s.ready_slot <= slot]
        transmission_attempts += len(senders)

        if len(senders) == 1:
            sender = senders[0]
            sender.queue -= 1
            sender.collisions = 0
            sender.strategy.on_success()
            successful_slots += 1
            busy_slots_left = FRAME_SLOTS - 1
        elif len(senders) > 1:
            collided_attempts += len(senders)
            for sender in senders:
                sender.collisions += 1
                wait = sender.strategy.on_collision(sender.collisions, backoff_rng)
                if wait is None:
                    sender.queue -= 1
                    sender.collisions = 0
                    sender.ready_slot = slot + 1
                else:
                    sender.ready_slot = slot + 1 + wait

    return {
        "algorithm": strategy,
        "station_count": station_count,
        "load": load,
        "seed": seed,
        "duration_slots": duration_slots,
        "successful_slots": successful_slots,
        "utilization": successful_slots / duration_slots,
        "transmission_attempts": transmission_attempts,
        "collided_attempts": collided_attempts,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="运行一次 CSMA/CD 仿真并打印结果。")
    parser.add_argument("--stations", type=int, required=True)
    parser.add_argument("--load", type=float, required=True)
    parser.add_argument("--slots", type=int, required=True)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--strategy", default="baseline")
    args = parser.parse_args()
    result = run_simulation(
        station_count=args.stations,
        load=args.load,
        duration_slots=args.slots,
        seed=args.seed,
        strategy=args.strategy,
    )
    for key, value in result.items():
        print(f"{key}: {value}")
    if result["transmission_attempts"]:
        print(
            "collision_probability: "
            f"{result['collided_attempts'] / result['transmission_attempts']}"
        )
