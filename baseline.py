"""郑炜旭负责：标准二进制指数退避算法（IEEE 802.3 截断二进制指数退避）。

规则：一帧第 n 次连续冲突后，站点从 0～2^min(n, 10) - 1 中均匀随机选择 k，
等待 k 个时间步后重新监听信道。一帧最多发送 16 次，第 16 次仍冲突则丢弃该帧。
"""

import random

BACKOFF_LIMIT = 10  # 指数上限：第 10 次及以后的冲突，退避范围固定为 0～1023。
ATTEMPT_LIMIT = 16  # 一帧最多发送 16 次（首次发送 + 15 次重传）。


def backoff_upper_bound(collisions: int) -> int:
    """返回一帧第 collisions 次连续冲突后允许的最大等待时间步数。"""
    return 2 ** min(collisions, BACKOFF_LIMIT) - 1


class BinaryExponentialBackoff:
    """标准退避策略。每个站点持有一个实例，接口约定见 simulation.py。"""

    def on_collision(self, collisions: int, rng: random.Random) -> int | None:
        if collisions >= ATTEMPT_LIMIT:
            return None
        return rng.randint(0, backoff_upper_bound(collisions))

    def on_success(self) -> None:
        # 标准算法只依赖当前帧的连续冲突次数，该次数由仿真传入，无需保存历史。
        pass
