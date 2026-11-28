"""钟东宇负责：基于冲突历史的自适应退避策略。

策略名称：冲突历史门控的自适应截断二进制指数退避
（History-Gated Adaptive Truncated Binary Exponential Backoff，HG-ATBEB）。

设计目标
--------
标准二进制指数退避（BEB）的两个固定参数在不同负载下并不总是合适：

1. 截断指数上限固定为 10，即第 10 次及以后的连续冲突只从 0～1023 中取等待值。
   当站点数量较多、网络持续过载时，多个站点会同时落入很深的冲突轮次，
   1023 的上限不足以把它们充分分散，冲突概率仍然很高。
2. 重传上限固定为 16。在本仿真中没有上层重传，第 16 次冲突后直接丢帧；
   丢帧后站点立即以最小窗口处理下一帧，容易在拥塞期形成新的冲突。

本策略只使用站点自身可观察到的冲突历史，不读取全局负载、站点数量或队列长度：

- ``collision_rate``：本站点最近发送尝试的冲突率 EWMA。
  每次冲突记 1，每次成功记 0，平滑系数 1/64，约 64 次尝试后收敛。
  它衡量“当前争用有多激烈”，而不是某一帧碰巧冲突了几次。选择冲突率而不是
  “连续冲突≥10 次的比例”，是因为后者在单个站点上的样本少、波动大，
  在预实验中无法稳定区分临界负载和过载。

控制规则
--------
- 冲突率 ≥ 0.60 时进入“拥塞态”：截断上限 10 → 11（最大窗口 1023 → 2047），
  同时把重传上限 16 → 20，避免拥塞期丢帧后立刻以最小窗口重发。
- 冲突率 < 0.57 时退出拥塞态（0.57 为迟滞下界，防止在阈值附近反复切换）。
- 前 64 次冲突为预热期，只更新统计量，不切换状态，避免仿真启动阶段的
  瞬时冲突把策略误判为拥塞。
- 冲突率 ≥ 0.30 时重传上限取 20，< 0.27 时回到 16；重传上限只影响
  第 16 次以后仍冲突的帧，因此低负载下与标准算法完全一致。

可解释性
--------
冲突率高说明多个站点在同一时间窗口内反复争用；此时把窗口上限加倍，
可以让深层冲突的站点等待得更分散，降低再次碰撞的概率。冲突率低说明
信道争用不激烈，保持标准窗口即可，盲目放大窗口只会增加空闲时间。
因此“冲突率高 → 扩大范围，冲突率低 → 保持标准范围”是有明确物理含义的
反馈控制，而不是针对实验数据的硬编码。

与标准算法的关系
----------------
- 当冲突率始终低于 0.30 时，本策略的窗口和重传上限与标准 BEB 完全相同。
- 当冲突率处于 0.30～0.60 时，只有重传上限从 16 提高到 20。
- 当冲突率超过 0.60 时，窗口上限和重传上限同时放宽。

接口与 `simulation.py` 的约定一致：每个站点持有一个独立实例，
随机数只从传入的 ``rng`` 取得。
"""

import random

# 冲突率 EWMA 的平滑系数：新样本权重。1/64 约等于最近 64 次尝试的加权平均。
EWMA_ALPHA = 1.0 / 64.0

# 预热冲突次数：前 64 次冲突只更新统计量，不切换状态。
WARMUP_COLLISIONS = 64

# 进入 / 退出拥塞态的冲突率阈值。两者之间是迟滞区间。
CONGESTION_ON = 0.60
CONGESTION_OFF = 0.57

# 截断指数上限：标准值为 10（窗口 0～1023），拥塞态放宽到 11（窗口 0～2047）。
CAP_NORMAL = 10
CAP_CONGESTED = 11

# 重传上限：标准值为 16，拥塞时放宽到 20。
RETRY_LIMIT_NORMAL = 16
RETRY_LIMIT_CONGESTED = 20

# 重传上限的切换阈值，同样带迟滞。
RETRY_RATE_ON = 0.30
RETRY_RATE_OFF = 0.27


class AdaptiveBackoff:
    """基于冲突历史的自适应退避策略，每个站点持有一个实例。"""

    def __init__(self) -> None:
        self.collision_rate = 0.0  # 最近发送尝试冲突率的 EWMA。
        self.collisions_seen = 0  # 已观察到的冲突次数，用于预热判断。
        self.cap = CAP_NORMAL  # 当前截断指数上限。
        self.retry_limit = RETRY_LIMIT_NORMAL  # 当前重传上限。

    def on_collision(self, collisions: int, rng: random.Random) -> int | None:
        """当前帧第 ``collisions`` 次连续冲突后调用，返回等待的时间步数。"""
        self.collisions_seen += 1
        self.collision_rate += EWMA_ALPHA * (1.0 - self.collision_rate)
        self._update_mode()

        if collisions >= self.retry_limit:
            return None  # 与本仿真约定一致：返回 None 表示丢弃当前帧。

        upper_bound = 2 ** min(collisions, self.cap)  # 窗口大小，等待值取 0～上界-1。
        return rng.randint(0, upper_bound - 1)

    def on_success(self) -> None:
        """当前站点一帧发送成功后调用，衰减冲突率并检查是否退出拥塞态。"""
        self.collision_rate -= EWMA_ALPHA * self.collision_rate
        self._update_mode()

    def _update_mode(self) -> None:
        """根据冲突率切换窗口上限和重传上限，带迟滞与预热。"""
        if self.collisions_seen <= WARMUP_COLLISIONS:
            return

        if self.cap == CAP_NORMAL and self.collision_rate >= CONGESTION_ON:
            self.cap = CAP_CONGESTED
        elif self.cap == CAP_CONGESTED and self.collision_rate < CONGESTION_OFF:
            self.cap = CAP_NORMAL

        if (
            self.retry_limit == RETRY_LIMIT_NORMAL
            and self.collision_rate >= RETRY_RATE_ON
        ):
            self.retry_limit = RETRY_LIMIT_CONGESTED
        elif (
            self.retry_limit == RETRY_LIMIT_CONGESTED
            and self.collision_rate < RETRY_RATE_OFF
        ):
            self.retry_limit = RETRY_LIMIT_NORMAL
