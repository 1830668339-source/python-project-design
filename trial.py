from dataclasses import dataclass
from psychopy import core, event
import stimuli
import random


@dataclass
class TrialCondition:
    trial_type: str            # 'search' / 'memory'
    soa: int                   # ms，233–866，步长 33
    match_type: str            # 'target' / 'distractor' / 'none'
    match_side: str            # 'left' / 'right'
    mem_left: str              # 颜色名
    mem_right: str
    target_color: str = None
    distractor_color: str = None
    target_gap: str = None     # 'up' / 'down'
    distractor_gap: str = None # 'left' / 'right'
    probe_color: str = None
    probe_is_memory: bool = None
    correct_key: str = None    # 搜索：'up'/'down'；记忆：'n'/'m'
    target_pos: str = None       # <--- 新增：记录目标位置（'top' 或 'bottom'）


def run_one_trial(win, cond, colors):
    """执行一个试次，返回记录字典。"""

    # ---------- 1. 初始化注视点和记忆项 ----------
    fix = stimuli.Fixation(size=stimuli.FIX_SIZE)
    fix.build(win)

    mem_left = stimuli.ColorPatch(
        colors[cond.mem_left], pos=stimuli.MEM_POS_L, size=stimuli.STIM_SIZE
    )
    mem_right = stimuli.ColorPatch(
        colors[cond.mem_right], pos=stimuli.MEM_POS_R, size=stimuli.STIM_SIZE
    )
    mem_left.build(win)
    mem_right.build(win)

    # ---------- 2. 先创建刺激字典 ----------
    stims = {
        "fix": fix,
        "mem_left": mem_left,
        "mem_right": mem_right,
    }

    # ---------- 3. 根据试次类型追加搜索/探测刺激 ----------
    if cond.trial_type == "search":
        # 注意：这里不再传 bg_color，因为新版 GapSquare 是多边形中空绘制
        if cond.target_pos == 'top':
            t_pos = stimuli.SEARCH_TOP
            d_pos = stimuli.SEARCH_BOTTOM
        else:
            t_pos = stimuli.SEARCH_BOTTOM
            d_pos = stimuli.SEARCH_TOP

        target = stimuli.GapSquare(
            colors[cond.target_color],
            pos=t_pos,                 # <--- 改用动态位置
            size=stimuli.STIM_SIZE,
            gap_dir=cond.target_gap,
            bg_color="gray"
        )
        distractor = stimuli.GapSquare(
            colors[cond.distractor_color],
            pos=d_pos,                 # <--- 改用动态位置
            size=stimuli.STIM_SIZE,
            gap_dir=cond.distractor_gap,
            bg_color="gray"
        )
        target.build(win)
        distractor.build(win)
        stims["target"] = target
        stims["distractor"] = distractor
    else:
        probe = stimuli.ColorPatch(
            colors[cond.probe_color], pos=(0, 0), size=stimuli.STIM_SIZE
        )
        probe.build(win)
        stims["probe"] = probe

    # ---------- 4. 注视点 500 ms ----------
    stims["fix"].draw()
    win.flip()
    core.wait(0.5)

    # ---------- 5. 两个记忆项同时呈现 1000 ms ----------
    stims["mem_left"].draw()
    stims["mem_right"].draw()
    win.flip()
    core.wait(1.0)

    # ---------- 6. 空屏 SOA（无线索，仅保留注视点） ----------
    stims["fix"].draw()
    win.flip()
    core.wait(cond.soa / 1000.0)

    # ---------- 7. 搜索或记忆探测（去掉中心十字） ----------
    event.clearEvents() #清理按键缓存
    timer = core.Clock()
    keys = []
    rt = None
    acc = 0
    response = None

    if cond.trial_type == "search":
        stims["target"].draw()
        stims["distractor"].draw()
        # 不画注视点，避免干扰搜索
        win.flip()

        while timer.getTime() < 2.5:
            k = event.getKeys(keyList=["1", "2", "escape"])
            if k:
                keys = k
                break

        rt = timer.getTime() if keys else None
        response = keys[0] if keys else None
        if response:
            acc = 1 if response == cond.correct_key else 0

    else:  # memory
        stims["probe"].draw()
        # 不画注视点，避免遮挡中央探测色块
        win.flip()

        while timer.getTime() < 2.5:
            k = event.getKeys(keyList=["3", "4", "escape"])
            if k:
                keys = k
                break

        rt = timer.getTime() if keys else None
        response = keys[0] if keys else None
        if response:
            response_yes = response == "3"
            acc = 1 if response_yes == cond.probe_is_memory else 0

    # ---------- 8. 试次间空屏 500 ms ----------
    win.flip()
    core.wait(0.5)

    # ---------- 9. 返回记录字典 ----------
    return {
        "trial_type": cond.trial_type,
        "soa": cond.soa,
        "match_type": cond.match_type,
        "match_side": cond.match_side,
        "target_gap": cond.target_gap,
        "distractor_gap": cond.distractor_gap, 
        "correct_key": cond.correct_key,
        "rt": rt,
        "acc": acc,
        "response": response,
    }

def generate_conditions(colors_list, n_search=120, n_memory=30):
    """
    完全复刻原 Matlab 代码的顺序与平衡逻辑生成试次。
    新增：目标位置（上/下）完全平衡。
    """
    conditions = []
    
    # --- 1. 生成 120 个搜索试次的基础组合 ---
    # 3 种匹配类型 × 2 种匹配侧 × 20 个 SOA 水平 = 120 种组合
    search_combos = []
    match_types = ['target', 'distractor', 'none']
    match_sides = ['left', 'right']
    soas = [int(round(233.33 + i * 33.33)) for i in range(20)]  # 233, 266, 300...
    
    for mt in match_types:
        for ms in match_sides:
            for soa in soas:
                search_combos.append((mt, ms, soa))
                
    # 打乱这 120 个搜索条件
    random.shuffle(search_combos)
    
    # 填充搜索试次的具体颜色、缺口和位置
    for idx, (mt, ms, soa) in enumerate(search_combos):
        # 随机选两个不同的记忆颜色
        mem_l, mem_r = random.sample(colors_list, 2)
        non_mem = [c for c in colors_list if c not in [mem_l, mem_r]]
        
        if mt == 'target':
            target_color = mem_l if ms == 'left' else mem_r
            distractor_color = random.choice(non_mem)
        elif mt == 'distractor':
            target_color = random.choice(non_mem)
            distractor_color = mem_l if ms == 'left' else mem_r
        else: # 'none'
            target_color, distractor_color = random.sample(non_mem, 2)
            
        # 生成缺口方向
        target_gap = random.choice(['up', 'down'])
        distractor_gap = random.choice(['left', 'right'])
        
        # 映射到 1, 2 按键
        correct_key = '1' if target_gap == 'up' else '2'
        
        # 关键修改：交替分配目标位置，保证上下各占一半
        # 由于 search_combos 已经随机打乱，idx 奇偶交替相当于随机且完美平衡
        target_pos = 'top' if idx % 2 == 0 else 'bottom'
        
        conditions.append(TrialCondition(
            trial_type='search', soa=soa, match_type=mt, match_side=ms,
            mem_left=mem_l, mem_right=mem_r,
            target_color=target_color, distractor_color=distractor_color,
            target_gap=target_gap, distractor_gap=distractor_gap,
            correct_key=correct_key, target_pos=target_pos  # 传入位置
        ))

    # --- 2. 生成 30 个记忆试次 ---
    for _ in range(n_memory):
        mem_l, mem_r = random.sample(colors_list, 2)
        is_memory = random.choice([True, False])
        if is_memory:
            probe_color = random.choice([mem_l, mem_r])
        else:
            probe_color = random.choice([c for c in colors_list if c not in [mem_l, mem_r]])
            
        soa = random.choice(soas)
        
        conditions.append(TrialCondition(
            trial_type='memory', soa=soa, match_type='none', match_side='none',
            mem_left=mem_l, mem_right=mem_r,
            probe_color=probe_color, probe_is_memory=is_memory
        ))
        
    # --- 3. 整体随机打乱 ---
    random.shuffle(conditions)
    return conditions
