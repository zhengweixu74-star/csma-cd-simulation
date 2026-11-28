"""钟东宇负责：自适应退避策略的单元测试（使用标准库 unittest）。

运行方式（Windows）：

    .\\.venv\\Scripts\\python.exe -m unittest discover -s tests -v
"""

import random
import unittest

from adaptive import (
    CAP_CONGESTED,
    CAP_NORMAL,
    CONGESTION_ON,
    RETRY_LIMIT_CONGESTED,
    RETRY_LIMIT_NORMAL,
    WARMUP_COLLISIONS,
    AdaptiveBackoff,
)


class RecordingRng:
    """记录 randint 调用上下界的假随机数生成器。"""

    def __init__(self) -> None:
        self.calls: list[tuple[int, int]] = []

    def randint(self, a: int, b: int) -> int:
        self.calls.append((a, b))
        return a


def make_congested(strategy: AdaptiveBackoff) -> None:
    """通过连续冲突把策略推入拥塞态。"""
    rng = random.Random(0)
    for _ in range(200):
        strategy.on_collision(1, rng)


class AdaptiveBackoffTest(unittest.TestCase):
    def test_initial_state_is_standard(self) -> None:
        strategy = AdaptiveBackoff()
        self.assertEqual(strategy.cap, CAP_NORMAL)
        self.assertEqual(strategy.retry_limit, RETRY_LIMIT_NORMAL)
        self.assertEqual(strategy.collision_rate, 0.0)

    def test_warmup_keeps_standard_mode(self) -> None:
        strategy = AdaptiveBackoff()
        rng = random.Random(0)
        for _ in range(WARMUP_COLLISIONS):
            strategy.on_collision(1, rng)
        self.assertEqual(strategy.cap, CAP_NORMAL)
        self.assertEqual(strategy.retry_limit, RETRY_LIMIT_NORMAL)
        self.assertGreaterEqual(strategy.collision_rate, CONGESTION_ON)

    def test_congestion_switches_cap_and_retry_limit(self) -> None:
        strategy = AdaptiveBackoff()
        make_congested(strategy)
        self.assertEqual(strategy.cap, CAP_CONGESTED)
        self.assertEqual(strategy.retry_limit, RETRY_LIMIT_CONGESTED)

    def test_normal_window_bound(self) -> None:
        strategy = AdaptiveBackoff()
        rng = RecordingRng()
        strategy.on_collision(3, rng)  # 第 1 次冲突，预热期内不会切换上限。
        self.assertEqual(rng.calls[-1], (0, 2**3 - 1))

    def test_congested_window_bound(self) -> None:
        strategy = AdaptiveBackoff()
        make_congested(strategy)
        rng = RecordingRng()
        strategy.on_collision(12, rng)
        self.assertEqual(rng.calls[-1], (0, 2**CAP_CONGESTED - 1))

    def test_retry_limit_drops_frame(self) -> None:
        strategy = AdaptiveBackoff()
        self.assertIsNone(strategy.on_collision(RETRY_LIMIT_NORMAL, random.Random(0)))

        make_congested(strategy)
        self.assertIsNotNone(
            strategy.on_collision(RETRY_LIMIT_NORMAL, random.Random(0))
        )
        self.assertIsNone(
            strategy.on_collision(RETRY_LIMIT_CONGESTED, random.Random(0))
        )

    def test_success_decays_collision_rate(self) -> None:
        strategy = AdaptiveBackoff()
        make_congested(strategy)
        before = strategy.collision_rate
        for _ in range(50):
            strategy.on_success()
        self.assertLess(strategy.collision_rate, before)

    def test_randomness_comes_only_from_passed_rng(self) -> None:
        first = AdaptiveBackoff()
        second = AdaptiveBackoff()
        outputs_first = [
            first.on_collision(collisions, random.Random(123))
            for collisions in (1, 2, 3, 4)
        ]
        outputs_second = [
            second.on_collision(collisions, random.Random(123))
            for collisions in (1, 2, 3, 4)
        ]
        self.assertEqual(outputs_first, outputs_second)


if __name__ == "__main__":
    unittest.main()
