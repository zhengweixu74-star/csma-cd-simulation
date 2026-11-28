"""钟东宇负责：标准算法与自适应算法的对比实验、重复运行及 CSV 数据导出。

实验设计
--------
- 站点数量：2、5、10、20。
- 负载水平：用“归一化输入流量” G 表示，G = station_count × load × FRAME_SLOTS。
  G = 1 表示每个时间步平均产生的发送需求恰好等于信道容量。取
  G ∈ {0.2, 0.4, 0.6, 0.8, 1.0, 1.2, 1.5, 2.0, 3.0, 5.0}，
  覆盖低负载、临界负载和过载。
- 每个 G 反推出每站点帧生成概率 load = G / (station_count × FRAME_SLOTS)，
  保留 6 位小数写入 CSV。
- 仿真时长 100000 个时间步（每步 51.2 μs，约 5.12 s 仿真时间）。
- 每个条件使用 10 组随机种子（1～10）。两种算法使用相同种子，因此帧到达序列
  完全相同，差异只来自退避策略。
- 结果逐次写入 data/results.csv，一行对应一次运行；同一条件的多次运行保留，
  由汇总表或绘图脚本取平均。

输出
----
- data/results.csv：逐次运行结果，字段与 data/README.md 一致。
- data/summary.csv：按算法、站点数量、负载分组的均值和标准差，供报告分析使用。

运行方式（Windows）：

    .\\.venv\\Scripts\\python.exe experiments.py

可用 --stations、--loads、--seeds、--slots、--output 覆盖默认值。
"""

import argparse
import csv
import statistics
from pathlib import Path

from simulation import FRAME_SLOTS, run_simulation

# 默认实验参数。修改后应同步报告中的“实验参数”一节。
DEFAULT_STATION_COUNTS = (2, 5, 10, 20)
DEFAULT_OFFERED_LOADS = (0.2, 0.4, 0.6, 0.8, 1.0, 1.2, 1.5, 2.0, 3.0, 5.0)
DEFAULT_SEEDS = tuple(range(1, 11))
DEFAULT_DURATION_SLOTS = 100_000
ALGORITHMS = ("baseline", "adaptive")

RESULT_FIELDS = (
    "algorithm",
    "station_count",
    "load",
    "seed",
    "duration_slots",
    "successful_slots",
    "utilization",
    "transmission_attempts",
    "collided_attempts",
)

SUMMARY_FIELDS = (
    "algorithm",
    "station_count",
    "load",
    "duration_slots",
    "runs",
    "mean_utilization",
    "std_utilization",
    "mean_collision_probability",
    "mean_transmission_attempts",
    "mean_collided_attempts",
)


def load_from_offered(offered_load: float, station_count: int) -> float:
    """把归一化输入流量 G 换算成每站点每时间步的帧生成概率。"""
    return round(offered_load / (station_count * FRAME_SLOTS), 6)


def collision_probability(row: dict) -> float | None:
    """经验冲突概率 = collided_attempts / transmission_attempts。"""
    attempts = row["transmission_attempts"]
    if not attempts:
        return None
    return row["collided_attempts"] / attempts


def run_experiments(
    station_counts,
    offered_loads,
    seeds,
    duration_slots: int,
) -> list[dict]:
    """按条件运行两种算法，返回逐次结果（未写文件）。"""
    rows: list[dict] = []
    total = len(station_counts) * len(offered_loads) * len(seeds) * len(ALGORITHMS)
    done = 0
    for station_count in station_counts:
        for offered in offered_loads:
            load = load_from_offered(offered, station_count)
            for seed in seeds:
                for algorithm in ALGORITHMS:
                    result = run_simulation(
                        station_count=station_count,
                        load=load,
                        duration_slots=duration_slots,
                        seed=seed,
                        strategy=algorithm,
                    )
                    rows.append({field: result[field] for field in RESULT_FIELDS})
                    done += 1
                if done % 20 == 0 or done == total:
                    print(f"  进度 {done}/{total}", flush=True)
    return rows


def write_results(rows: list[dict], path: Path) -> None:
    """写入逐次运行结果，字段顺序与原有 results.csv 表头一致。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=RESULT_FIELDS, lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(rows)


def summarize(rows: list[dict]) -> list[dict]:
    """按算法、站点数量、负载、仿真时长分组，计算均值和标准差。"""
    groups: dict[tuple, list[dict]] = {}
    for row in rows:
        key = (
            row["algorithm"],
            row["station_count"],
            row["load"],
            row["duration_slots"],
        )
        groups.setdefault(key, []).append(row)

    summary: list[dict] = []
    for (algorithm, station_count, load, duration_slots), group in sorted(groups.items()):
        utilizations = [row["utilization"] for row in group]
        probabilities = [
            probability
            for row in group
            if (probability := collision_probability(row)) is not None
        ]
        summary.append(
            {
                "algorithm": algorithm,
                "station_count": station_count,
                "load": load,
                "duration_slots": duration_slots,
                "runs": len(group),
                "mean_utilization": statistics.fmean(utilizations),
                "std_utilization": (
                    statistics.stdev(utilizations) if len(utilizations) > 1 else 0.0
                ),
                "mean_collision_probability": (
                    statistics.fmean(probabilities) if probabilities else ""
                ),
                "mean_transmission_attempts": statistics.fmean(
                    row["transmission_attempts"] for row in group
                ),
                "mean_collided_attempts": statistics.fmean(
                    row["collided_attempts"] for row in group
                ),
            }
        )
    return summary


def write_summary(summary: list[dict], path: Path) -> None:
    """写入分组汇总表。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=SUMMARY_FIELDS, lineterminator="\n"
        )
        writer.writeheader()
        for row in summary:
            formatted = dict(row)
            for field in (
                "mean_utilization",
                "std_utilization",
                "mean_collision_probability",
                "mean_transmission_attempts",
                "mean_collided_attempts",
            ):
                value = formatted[field]
                if isinstance(value, float):
                    formatted[field] = f"{value:.6f}"
            writer.writerow(formatted)


def print_comparison(summary: list[dict]) -> None:
    """在终端打印“标准 vs 自适应”的均值对比，便于运行后快速检查。"""
    table = {
        (row["algorithm"], row["station_count"], row["load"]): row for row in summary
    }
    print()
    print("站点  G      标准利用率  自适应利用率  差值      标准冲突率  自适应冲突率")
    for station_count in sorted({row["station_count"] for row in summary}):
        loads = sorted(
            {
                row["load"]
                for row in summary
                if row["station_count"] == station_count
            }
        )
        for load in loads:
            base = table.get(("baseline", station_count, load))
            adaptive = table.get(("adaptive", station_count, load))
            if not base or not adaptive:
                continue
            offered = station_count * load * FRAME_SLOTS
            delta = adaptive["mean_utilization"] - base["mean_utilization"]
            print(
                f"{station_count:>4}  {offered:<5.1f}  "
                f"{base['mean_utilization']:>10.4f}  "
                f"{adaptive['mean_utilization']:>12.4f}  "
                f"{delta:>+8.4f}  "
                f"{base['mean_collision_probability']:>10.3f}  "
                f"{adaptive['mean_collision_probability']:>12.3f}"
            )


def main() -> None:
    parser = argparse.ArgumentParser(description="运行 CSMA/CD 退避算法对比实验。")
    parser.add_argument(
        "--stations",
        type=int,
        nargs="+",
        default=list(DEFAULT_STATION_COUNTS),
        help="站点数量列表，默认 2 5 10 20",
    )
    parser.add_argument(
        "--loads",
        type=float,
        nargs="+",
        default=list(DEFAULT_OFFERED_LOADS),
        help="归一化输入流量 G 列表，默认 0.2 … 5.0",
    )
    parser.add_argument(
        "--seeds",
        type=int,
        nargs="+",
        default=list(DEFAULT_SEEDS),
        help="随机种子列表，默认 1～10",
    )
    parser.add_argument(
        "--slots",
        type=int,
        default=DEFAULT_DURATION_SLOTS,
        help="每个条件的仿真时间步数，默认 100000",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/results.csv"),
        help="逐次结果输出路径，默认 data/results.csv",
    )
    parser.add_argument(
        "--summary",
        type=Path,
        default=Path("data/summary.csv"),
        help="分组汇总输出路径，默认 data/summary.csv",
    )
    args = parser.parse_args()

    for station_count in args.stations:
        if station_count < 1:
            parser.error("站点数量至少为 1。")
    for offered in args.loads:
        if offered <= 0:
            parser.error("归一化输入流量必须为正数。")
    for station_count in args.stations:
        for offered in args.loads:
            load = load_from_offered(offered, station_count)
            if not 0 <= load <= 1:
                parser.error(
                    f"站点数 {station_count}、G={offered} 对应的 load={load} 超出 0～1。"
                )

    print(
        f"实验条件：{len(args.stations)} 种站点数 × {len(args.loads)} 种负载 × "
        f"{len(args.seeds)} 组种子 × {len(ALGORITHMS)} 种算法 = "
        f"{len(args.stations) * len(args.loads) * len(args.seeds) * len(ALGORITHMS)} 次运行"
    )
    print(f"每次仿真 {args.slots} 个时间步")

    rows = run_experiments(
        station_counts=args.stations,
        offered_loads=args.loads,
        seeds=args.seeds,
        duration_slots=args.slots,
    )
    write_results(rows, args.output)
    summary = summarize(rows)
    write_summary(summary, args.summary)
    print_comparison(summary)
    print()
    print(f"已写入 {args.output}（{len(rows)} 行）和 {args.summary}（{len(summary)} 行）。")


if __name__ == "__main__":
    main()
