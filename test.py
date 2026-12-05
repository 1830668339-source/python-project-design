from psychopy import visual, core
from trial import TrialCondition, run_one_trial
import random

def main():
    colors = {
        "red": "red",
        "green": "green",
        "blue": "blue",
        "yellow": "yellow",
        "purple": "purple",
        "orange": "orange",
    }

    win = visual.Window(
        size=(1024, 768),
        color="gray",
        units="pix",
        fullscr=True,
    )

    conditions = [
        # 1. 搜索：目标匹配左侧记忆项，目标缺口朝上
        TrialCondition(
            trial_type="search",
            soa=400,
            match_type="target",
            match_side="left",
            mem_left="red",
            mem_right="blue",
            target_color="red",
            distractor_color="green",
            target_gap="up",
            distractor_gap="left",
            correct_key="1",
        ),
        # 2. 搜索：干扰匹配右侧记忆项，目标缺口朝下
        TrialCondition(
            trial_type="search",
            soa=1500,
            match_type="distractor",
            match_side="right",
            mem_left="red",
            mem_right="blue",
            target_color="yellow",
            distractor_color="blue",
            target_gap="down",
            distractor_gap="right",
            correct_key="2",
        ),
        # 3. 搜索：都不匹配
        TrialCondition(
            trial_type="search",
            soa=2500,
            match_type="none",
            match_side="left",
            mem_left="red",
            mem_right="blue",
            target_color="green",
            distractor_color="yellow",
            target_gap="up",
            distractor_gap="left",
            correct_key="1",
        ),
        # 4. 记忆：探测色是记忆项之一
        TrialCondition(
            trial_type="memory",
            soa=100,
            match_type="none",
            match_side="left",
            mem_left="red",
            mem_right="blue",
            probe_color="red",
            probe_is_memory=True,
        ),
        # 5. 记忆：探测色不是记忆项
        TrialCondition(
            trial_type="memory",
            soa=500,
            match_type="none",
            match_side="left",
            mem_left="red",
            mem_right="blue",
            probe_color="green",
            probe_is_memory=False,
        ),
    ]

    records = []
    for i, cond in enumerate(conditions):
        print(f"\n--- Trial {i + 1}: {cond.trial_type} / {cond.match_type} ---")
        record = run_one_trial(win, cond, colors)
        records.append(record)
        print(record)

    win.close()
    core.quit()


if __name__ == "__main__":
    main()