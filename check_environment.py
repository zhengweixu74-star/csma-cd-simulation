"""核对统一 Python 环境、依赖版本、CSV 读写及 PNG 绘图能力。"""

import csv
from importlib import metadata
import io
import os
from pathlib import Path
import platform
import struct
import subprocess
import sys
import sysconfig
import tempfile


def main() -> int:
    project_dir = Path(__file__).resolve().parent
    expected_python = (project_dir / ".python-version").read_text(
        encoding="utf-8"
    ).strip()
    actual_python = ".".join(str(part) for part in sys.version_info[:3])
    errors = []

    print(f"系统：{platform.system()} {platform.machine()}")
    print(f"解释器：{sys.executable}")
    print(f"Python：{actual_python}，要求：{expected_python}")

    if sys.implementation.name != "cpython":
        errors.append("请使用 CPython。")
    if actual_python != expected_python or sys.version_info.releaselevel != "final":
        errors.append(f"请使用正式版 Python {expected_python}。")
    if struct.calcsize("P") * 8 != 64:
        errors.append("请安装 64 位 Python。")
    if sysconfig.get_config_var("Py_GIL_DISABLED"):
        errors.append("请使用标准版 Python，不使用自由线程版本。")
    if Path(sys.prefix).resolve() != (project_dir / ".venv").resolve():
        errors.append("当前解释器不属于项目 .venv，请使用文档中的运行命令。")

    for line in (project_dir / "requirements.txt").read_text(
        encoding="utf-8"
    ).splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        name, expected_version = line.strip().split("==")
        try:
            actual_version = metadata.version(name)
        except metadata.PackageNotFoundError:
            actual_version = "未安装"
        print(f"{name}：{actual_version}，要求：{expected_version}")
        if actual_version != expected_version:
            errors.append(f"{name} 版本不一致，请重新按 requirements.txt 安装。")

    if errors:
        for error in errors:
            print(f"未通过：{error}")
        return 1

    # pip 检查已安装依赖之间是否满足各自声明的版本要求。
    result = subprocess.run([sys.executable, "-m", "pip", "check"], check=False)
    if result.returncode:
        return 1

    # 临时字体缓存放入系统临时目录；不生成项目图片或实验数据。
    with tempfile.TemporaryDirectory(prefix="csma-env-") as temporary_dir:
        os.environ["MPLCONFIGDIR"] = temporary_dir
        import matplotlib

        matplotlib.use("Agg")
        matplotlib.rcParams["font.family"] = "DejaVu Sans"
        from matplotlib.backends.backend_agg import FigureCanvasAgg
        from matplotlib.figure import Figure

        figure = Figure(figsize=(4, 3))
        FigureCanvasAgg(figure)
        axes = figure.subplots()
        axes.plot([0.1, 0.5, 0.9], [0.2, 0.6, 0.7], label="Environment check")
        axes.set_xlabel("Load")
        axes.set_ylabel("Channel utilization")
        axes.legend()
        image = io.BytesIO()
        figure.savefig(image, format="png")
        if not image.getvalue().startswith(b"\x89PNG\r\n\x1a\n"):
            print("未通过：PNG 绘图输出无效。")
            return 1

    text = io.StringIO(newline="")
    row = ["郑炜旭", "钟东宇", "钟妍", "0.5"]
    csv.writer(text).writerow(row)
    encoded = text.getvalue().encode("utf-8")
    restored = list(csv.reader(io.StringIO(encoded.decode("utf-8"), newline="")))
    if restored != [row]:
        print("未通过：UTF-8 CSV 读写结果不一致。")
        return 1

    print("环境检查通过：Python、项目虚拟环境、全部固定依赖、PNG 绘图及 UTF-8 CSV 读写正常。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
