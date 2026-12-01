"""生成实验 1 和 2 的试次排程，供 run_experiment.py 呈现和记录。"""

from dataclasses import dataclass
from random import Random


COLORS = {
    "cyan": (5, 200, 200),
    "red": (200, 80, 40),
    "yellow": (200, 200, 5),
    # 原文的蓝色与青色 RGB 相同，这里暂用可区分的蓝色。
    "blue": (45, 90, 220),
    "purple": (112, 48, 160),
    "green": (50, 200, 50),
}
# 以 60 Hz 的帧数表示延迟：14 到 52 帧，每次增加 2 帧，共 20 个时间点。
SOA_FRAMES_60HZ = tuple(range(14, 53, 2))


@dataclass(frozen=True)
class Trial:
    """单个试次的配置。某类任务用不到的字段保留为空字符串。"""

    task: str
    soa_frames_60hz: int
    left_color: str
    right_color: str
    cue_side: str = ""  # 回溯线索的位置，实验 2 没有线索。
    match_side: str = ""  # 匹配颜色在记忆阵列中的位置，取 left 或 right。
    match_role: str = ""  # 颜色在作答画面中由目标、干扰项或探测项呈现的条件。
    target_position: str = ""  # 搜索目标在屏幕上方或下方。
    target_gap: str = ""
    distractor_gap: str = ""
    target_color: str = ""
    distractor_color: str = ""
    probe_color: str = ""
    correct_key: str = ""


def make_block(experiment, rng: Random, block_index, demo=False):
    """生成一个区块。block_index 从 0 开始，rng 控制抽样与试次顺序。"""

    # 五种搜索条件：无匹配、目标匹配左/右颜色、干扰项匹配左/右颜色。
    conditions = [("neutral", "")]
    conditions += [
        (role, side)
        for role in ("target", "distractor")
        for side in ("left", "right")
    ]
    trials = []
    soas = SOA_FRAMES_60HZ
    if demo:
        # 演示模式每隔 5 个时间点取一个，共取 4 个。
        soas = soas[::5]

    for soa_index, soa in enumerate(soas):
        # 正式模式每个延迟有 6 个搜索试次：五种条件各出现一次，
        # 第六个随区块和延迟索引轮换，20 个延迟共 120 个搜索试次。
        extra = conditions[(soa_index + block_index) % len(conditions)]
        cells = conditions if demo else [*conditions, extra]
        for cell_index, (role, side) in enumerate(cells):
            cue = ""
            if experiment == 1:
                # 线索左右侧按区块、延迟和条件索引轮换。
                cue = ("left", "right")[(block_index + soa_index + cell_index) % 2]
            # 左右记忆颜色不重复。目标与干扰项先取两个新颜色，
            # 再按条件替换其中一个，确保最多一项匹配记忆颜色。
            memory = dict(zip(("left", "right"), rng.sample(list(COLORS), 2)))
            unused = [color for color in COLORS if color not in memory.values()]
            target, distractor = rng.sample(unused, 2)
            if role == "target":
                target = memory[side]
            if role == "distractor":
                distractor = memory[side]
            target_gap = rng.choice(("up", "down"))
            trials.append(Trial(
                "search", soa, memory["left"], memory["right"], cue, side, role,
                rng.choice(("top", "bottom")), target_gap,
                rng.choice(("left", "right")), target, distractor,
                correct_key="a" if target_gap == "up" else "z",
            ))

    # 正式模式 30 个记忆探测中有 15 个匹配任一记忆项。
    # 演示模式共 5 个探测，匹配次数随区块索引在 2 和 3 之间轮换。
    recall_count = 5 if demo else 30
    match_count = recall_count // 2 + (recall_count % 2) * (block_index % 2)
    # 先让每个延迟至少出现一次，再有放回地抽取剩余的延迟。
    probe_soas = rng.sample(list(soas), min(recall_count, len(soas)))
    probe_soas.extend(rng.choices(soas, k=recall_count - len(probe_soas)))
    rng.shuffle(probe_soas)
    for index, soa in enumerate(probe_soas):
        memory = dict(zip(("left", "right"), rng.sample(list(COLORS), 2)))
        side = ""
        cue = ""
        if index < match_count:
            # 匹配项在记忆阵列中左右轮换，跨相邻两区块平衡。
            side = ("left", "right")[(index + block_index) % 2]
        if experiment == 1:
            # 线索每两个探测试次换边，使匹配项有时被提示、有时未被提示。
            cue = ("left", "right")[(index // 2 + block_index) % 2]
        unused = [color for color in COLORS if color not in memory.values()]
        probe = memory[side] if side else rng.choice(unused)
        trials.append(Trial(
            "recall", soa, memory["left"], memory["right"], cue, side,
            "probe_match" if side else "probe_novel",
            probe_color=probe, correct_key="n" if side else "m",
        ))

    # 混排搜索与记忆探测试次，避免按生成顺序成组出现。
    rng.shuffle(trials)
    return trials
