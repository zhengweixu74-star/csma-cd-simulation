"""钟妍负责：读取实验数据，使用 matplotlib 绘制对比曲线。

读取 data/results.csv，按“算法、站点数量、负载、仿真时长”分组，对同一组的多次
利用率结果取平均。每种站点数量输出一张图 figures/utilization_n{站点数}.png，
横轴为每站点负载 load，纵轴为信道利用率，包含标准与自适应两条曲线。
"""

import csv
from pathlib import Path
import statistics

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RESULTS_PATH = Path("data/results.csv")
FIGURES_DIR = Path("figures")
CURVES = (
    ("baseline", "标准二进制指数退避", "#1f77b4", "o"),
    ("adaptive", "自适应退避", "#d62728", "s"),
)

# 依次尝试 Mac、Windows 的中文字体，缺字时由下一个字体补齐。
plt.rcParams["font.sans-serif"] = [
    "PingFang SC",
    "Heiti SC",
    "Microsoft YaHei",
    "SimHei",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False


def mean_utilization(path: Path) -> dict[tuple[str, int, int, float], float]:
    """返回 {(算法, 站点数, 仿真时长, load): 利用率均值}。"""
    groups: dict[tuple[str, int, int, float], list[float]] = {}
    with path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            key = (
                row["algorithm"],
                int(row["station_count"]),
                int(row["duration_slots"]),
                float(row["load"]),
            )
            groups.setdefault(key, []).append(float(row["utilization"]))
    return {key: statistics.fmean(values) for key, values in groups.items()}


def main() -> None:
    means = mean_utilization(RESULTS_PATH)
    FIGURES_DIR.mkdir(exist_ok=True)

    for station_count, duration in sorted({(key[1], key[2]) for key in means}):
        figure, axis = plt.subplots(figsize=(6.4, 4.4))
        for algorithm, label, color, marker in CURVES:
            points = sorted(
                (load, utilization)
                for (algo, count, slots, load), utilization in means.items()
                if (algo, count, slots) == (algorithm, station_count, duration)
            )
            axis.plot(
                [load for load, _ in points],
                [utilization for _, utilization in points],
                marker=marker,
                markersize=4,
                linewidth=1.6,
                color=color,
                label=label,
            )
        axis.set_title(f"{station_count} 个站点的信道利用率对比")
        axis.set_xlabel("每站点负载 load（每个时间步产生新帧的概率）")
        axis.set_ylabel("信道利用率")
        axis.set_xlim(left=0)
        axis.set_ylim(0, 1.02)
        axis.grid(alpha=0.3)
        axis.legend(loc="lower right")
        figure.tight_layout()
        path = FIGURES_DIR / f"utilization_n{station_count}.png"
        figure.savefig(path, dpi=160)
        plt.close(figure)
        print(f"已生成 {path}")


if __name__ == "__main__":
    main()
