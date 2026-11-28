"""钟东宇负责：实验数据的分组统计与结果分析图。

读取 ``data/results.csv``（逐次运行结果），按“算法 × 站点数量 × 负载”分组，
计算信道利用率和冲突概率的均值、标准差，并生成报告用的分析图：

- figures/zd_utilization_vs_load.png：各站点数量下两种算法的利用率-负载曲线
- figures/zd_collision_vs_load.png：冲突概率-负载曲线
- figures/zd_utilization_vs_collision.png：利用率-冲突概率散点图
- figures/zd_utilization_gain.png：自适应算法相对标准算法的利用率差值

钟妍的 ``plot.py`` 负责最终对比曲线；本脚本面向结果分析，图名以 ``zd_`` 开头，
不覆盖 ``plot.py`` 的输出。

运行方式（Windows）：

    .\\.venv\\Scripts\\python.exe analysis.py
"""

import argparse
import csv
import os
import statistics
import tempfile
from pathlib import Path

# matplotlib 默认把字体缓存写到用户目录；在受限环境中改用临时目录。
os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "csma-mpl-cache"))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from simulation import FRAME_SLOTS  # noqa: E402

DEFAULT_RESULTS_PATH = Path("data/results.csv")
DEFAULT_FIGURES_DIR = Path("figures")
ALGORITHMS = ("baseline", "adaptive")
ALGORITHM_LABELS = {"baseline": "标准 BEB", "adaptive": "自适应策略"}
COLORS = {"baseline": "#1f77b4", "adaptive": "#d62728"}

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def read_results(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        for field in (
            "station_count",
            "seed",
            "duration_slots",
            "successful_slots",
            "transmission_attempts",
            "collided_attempts",
        ):
            row[field] = int(row[field])
        for field in ("load", "utilization"):
            row[field] = float(row[field])
    return rows


def aggregate(rows: list[dict]) -> dict[tuple[str, int, float], dict]:
    """按算法、站点数、load 分组，返回均值、标准差和冲突概率。"""
    groups: dict[tuple[str, int, float], list[dict]] = {}
    for row in rows:
        key = (row["algorithm"], row["station_count"], row["load"])
        groups.setdefault(key, []).append(row)
    aggregated: dict[tuple[str, int, float], dict] = {}
    for key, group in groups.items():
        utilizations = [row["utilization"] for row in group]
        probabilities = [
            row["collided_attempts"] / row["transmission_attempts"]
            for row in group
            if row["transmission_attempts"]
        ]
        aggregated[key] = {
            "runs": len(group),
            "utilization": statistics.fmean(utilizations),
            "utilization_std": (
                statistics.stdev(utilizations) if len(utilizations) > 1 else 0.0
            ),
            "collision_probability": (
                statistics.fmean(probabilities) if probabilities else 0.0
            ),
        }
    return aggregated


def offered_load(station_count: int, load: float) -> float:
    return station_count * load * FRAME_SLOTS


def condition_curve(
    aggregated: dict, station_count: int, algorithm: str
) -> list[tuple[float, float, float, float]]:
    """返回 (G, 利用率均值, 利用率标准差, 冲突概率) 列表，按 G 排序。"""
    curve = []
    for (algo, count, load), values in aggregated.items():
        if algo == algorithm and count == station_count:
            curve.append(
                (
                    offered_load(count, load),
                    values["utilization"],
                    values["utilization_std"],
                    values["collision_probability"],
                )
            )
    return sorted(curve)


def plot_utilization(
    aggregated: dict, station_counts: list[int], figures_dir: Path
) -> Path:
    figure, axes = plt.subplots(2, 2, figsize=(11, 8), sharex=True, sharey=True)
    for axis, station_count in zip(axes.flat, station_counts):
        for algorithm in ALGORITHMS:
            curve = condition_curve(aggregated, station_count, algorithm)
            xs = [point[0] for point in curve]
            ys = [point[1] for point in curve]
            errors = [point[2] for point in curve]
            axis.errorbar(
                xs,
                ys,
                yerr=errors,
                marker="o",
                markersize=4,
                linewidth=1.6,
                capsize=2,
                color=COLORS[algorithm],
                label=ALGORITHM_LABELS[algorithm],
            )
        axis.plot([0, 5], [0, 5], linestyle=":", color="gray", linewidth=1, label="y = G")
        axis.set_title(f"{station_count} 个站点")
        axis.grid(alpha=0.3)
        axis.set_xlim(0, 5.2)
        axis.set_ylim(0, 1.02)
    for axis in axes[-1]:
        axis.set_xlabel("归一化输入流量 G = N × load × 10")
    for axis in axes[:, 0]:
        axis.set_ylabel("信道利用率")
    axes[0, 0].legend(loc="lower right", fontsize=9)
    figure.suptitle("标准 BEB 与自适应策略的信道利用率对比（10 组种子均值 ± 标准差）")
    figure.tight_layout()
    path = figures_dir / "zd_utilization_vs_load.png"
    figure.savefig(path, dpi=180)
    plt.close(figure)
    return path


def plot_collision(
    aggregated: dict, station_counts: list[int], figures_dir: Path
) -> Path:
    figure, axes = plt.subplots(2, 2, figsize=(11, 8), sharex=True, sharey=True)
    for axis, station_count in zip(axes.flat, station_counts):
        for algorithm in ALGORITHMS:
            curve = condition_curve(aggregated, station_count, algorithm)
            xs = [point[0] for point in curve]
            ys = [point[3] for point in curve]
            axis.plot(
                xs,
                ys,
                marker="s" if algorithm == "adaptive" else "o",
                markersize=4,
                linewidth=1.6,
                color=COLORS[algorithm],
                label=ALGORITHM_LABELS[algorithm],
            )
        axis.set_title(f"{station_count} 个站点")
        axis.grid(alpha=0.3)
        axis.set_xlim(0, 5.2)
        axis.set_ylim(0, 1.0)
    for axis in axes[-1]:
        axis.set_xlabel("归一化输入流量 G")
    for axis in axes[:, 0]:
        axis.set_ylabel("经验冲突概率")
    axes[0, 0].legend(loc="upper left", fontsize=9)
    figure.suptitle("冲突概率随负载的变化（10 组种子均值）")
    figure.tight_layout()
    path = figures_dir / "zd_collision_vs_load.png"
    figure.savefig(path, dpi=180)
    plt.close(figure)
    return path


def plot_relationship(
    aggregated: dict, station_counts: list[int], figures_dir: Path
) -> Path:
    figure, axis = plt.subplots(figsize=(8.5, 6.2))
    norm = matplotlib.colors.Normalize(vmin=0.2, vmax=5.0)
    for algorithm in ALGORITHMS:
        xs, ys, colors = [], [], []
        for station_count in station_counts:
            for point in condition_curve(aggregated, station_count, algorithm):
                xs.append(point[3])
                ys.append(point[1])
                colors.append(point[0])
        axis.scatter(
            xs,
            ys,
            c=colors,
            cmap="viridis",
            norm=norm,
            s=46,
            marker="s" if algorithm == "adaptive" else "o",
            edgecolor="black",
            linewidth=0.4,
            alpha=0.9,
            label=ALGORITHM_LABELS[algorithm],
        )
    scalar_mappable = matplotlib.cm.ScalarMappable(norm=norm, cmap="viridis")
    colorbar = figure.colorbar(scalar_mappable, ax=axis, pad=0.02)
    colorbar.set_label("归一化输入流量 G")
    axis.set_xlabel("经验冲突概率")
    axis.set_ylabel("信道利用率")
    axis.set_xlim(0, 1.0)
    axis.set_ylim(0, 1.02)
    axis.grid(alpha=0.3)
    axis.legend(
        fontsize=8,
        loc="lower left",
        frameon=True,
        title="标记形状",
        title_fontsize=8,
    )
    axis.set_title("利用率与冲突概率的关系（颜色表示负载 G）")
    figure.tight_layout()
    path = figures_dir / "zd_utilization_vs_collision.png"
    figure.savefig(path, dpi=180)
    plt.close(figure)
    return path


def plot_gain(
    aggregated: dict, station_counts: list[int], figures_dir: Path
) -> Path:
    figure, axis = plt.subplots(figsize=(8, 5))
    palette = plt.get_cmap("tab10")
    for index, station_count in enumerate(station_counts):
        base = {
            offered_load(station_count, key[2]): values["utilization"]
            for key, values in aggregated.items()
            if key[0] == "baseline" and key[1] == station_count
        }
        adaptive = {
            offered_load(station_count, key[2]): values["utilization"]
            for key, values in aggregated.items()
            if key[0] == "adaptive" and key[1] == station_count
        }
        xs = sorted(set(base) & set(adaptive))
        gains = [(adaptive[x] - base[x]) * 100 for x in xs]
        axis.plot(
            xs,
            gains,
            marker="o",
            linewidth=1.8,
            color=palette(index),
            label=f"{station_count} 个站点",
        )
    axis.axhline(0, color="black", linewidth=0.8)
    axis.set_xlabel("归一化输入流量 G")
    axis.set_ylabel("自适应利用率 − 标准利用率（百分点）")
    axis.set_xlim(0, 5.2)
    axis.grid(alpha=0.3)
    axis.legend(fontsize=9)
    axis.set_title("自适应策略的利用率增益（10 组种子均值）")
    figure.tight_layout()
    path = figures_dir / "zd_utilization_gain.png"
    figure.savefig(path, dpi=180)
    plt.close(figure)
    return path


def print_tables(aggregated: dict, station_counts: list[int]) -> None:
    print()
    print("站点  G      标准利用率  自适应利用率  差值(pp)  标准冲突率  自适应冲突率")
    for station_count in station_counts:
        base = {
            offered_load(station_count, key[2]): values
            for key, values in aggregated.items()
            if key[0] == "baseline" and key[1] == station_count
        }
        adaptive = {
            offered_load(station_count, key[2]): values
            for key, values in aggregated.items()
            if key[0] == "adaptive" and key[1] == station_count
        }
        for offered in sorted(set(base) & set(adaptive)):
            b = base[offered]
            a = adaptive[offered]
            print(
                f"{station_count:>4}  {offered:<5.1f}  "
                f"{b['utilization']:>10.4f}  {a['utilization']:>12.4f}  "
                f"{(a['utilization'] - b['utilization']) * 100:>+8.2f}  "
                f"{b['collision_probability']:>10.3f}  "
                f"{a['collision_probability']:>12.3f}"
            )


def print_paired_differences(rows: list[dict]) -> None:
    """按相同种子配对比较两种算法，输出差值的均值与 95% 置信区间。"""
    by_condition: dict[tuple[int, float, int], dict[str, float]] = {}
    for row in rows:
        key = (row["station_count"], row["load"], row["seed"])
        by_condition.setdefault(key, {})[row["algorithm"]] = row["utilization"]

    paired: dict[tuple[int, float], list[float]] = {}
    for (station_count, load, _seed), values in by_condition.items():
        if "baseline" in values and "adaptive" in values:
            paired.setdefault((station_count, load), []).append(
                values["adaptive"] - values["baseline"]
            )

    # t_{0.975, 9} ≈ 2.262，样本量为 10；其他样本量用正态近似 1.96。
    print()
    print("配对差值（自适应 - 标准，pp）与 95% 置信区间")
    print("站点  G      均值差值   标准误    95% CI 下限  上限")
    for (station_count, load), differences in sorted(paired.items()):
        count = len(differences)
        mean = statistics.fmean(differences)
        error = statistics.stdev(differences) / count**0.5 if count > 1 else 0.0
        critical = 2.262 if count == 10 else 1.96
        print(
            f"{station_count:>4}  {offered_load(station_count, load):<5.1f}  "
            f"{mean * 100:>+9.2f}  {error * 100:>8.2f}  "
            f"{(mean - critical * error) * 100:>+11.2f}  "
            f"{(mean + critical * error) * 100:>+8.2f}"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="统计实验数据并生成分析图。")
    parser.add_argument(
        "--results",
        type=Path,
        default=DEFAULT_RESULTS_PATH,
        help="逐次结果 CSV，默认 data/results.csv",
    )
    parser.add_argument(
        "--figures",
        type=Path,
        default=DEFAULT_FIGURES_DIR,
        help="图片输出目录，默认 figures",
    )
    args = parser.parse_args()

    if not args.results.exists():
        raise SystemExit(f"找不到 {args.results}，请先运行 experiments.py。")
    rows = read_results(args.results)
    station_counts = sorted({row["station_count"] for row in rows})
    aggregated = aggregate(rows)

    args.figures.mkdir(parents=True, exist_ok=True)
    paths = [
        plot_utilization(aggregated, station_counts, args.figures),
        plot_collision(aggregated, station_counts, args.figures),
        plot_relationship(aggregated, station_counts, args.figures),
        plot_gain(aggregated, station_counts, args.figures),
    ]
    print_tables(aggregated, station_counts)
    print_paired_differences(rows)
    print()
    for path in paths:
        print(f"已生成 {path}")


if __name__ == "__main__":
    main()
