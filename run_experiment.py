"""运行实验 1 或 2，也可只生成试次排程并导出 CSV。"""

import argparse
import csv
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from random import Random, SystemRandom
import re
from time import perf_counter, sleep

from design import COLORS, Trial, make_block


ROOT = Path(__file__).resolve().parent
BACKGROUND = (128, 128, 128)
BLACK = (0, 0, 0)
FPS = 60  # 用于把排程中的 60 Hz 参考帧数换算成秒。
# Trial 的字段记录实验条件，额外字段记录本次运行的时间戳与作答结果。
FIELDS = [
    "participant", "experiment", "mode", "seed", "block", "trial",
    *Trial.__dataclass_fields__, "item", "planned_soa_ms", "actual_soa_ms",
    "fixation_onset_s", "memory_onset_s", "memory_offset_s", "cue_onset_s",
    "cue_offset_s", "probe_onset_s", "response_key", "rt_ms", "correct",
]


class Aborted(Exception):
    """关闭窗口或按 Esc 时，用于结束会话并释放窗口资源。"""

    pass


class Display:
    """负责刺激绘制、翻屏计时和按键采集。"""

    def __init__(self, pygame, args):
        self.pg = pygame
        flags = pygame.SCALED | (0 if args.windowed else pygame.FULLSCREEN)
        self.screen = pygame.display.set_mode((1024, 768), flags, vsync=1)
        pygame.display.set_caption("Visual working memory")
        self.font = pygame.font.Font(None, 29)
        self.origin = perf_counter()  # CSV 中的阶段时间戳相对此时刻计算。

    def events(self):
        for event in self.pg.event.get():
            if event.type == self.pg.QUIT:
                raise Aborted
            if event.type == self.pg.KEYDOWN:
                if event.key == self.pg.K_ESCAPE:
                    raise Aborted
                yield self.pg.key.name(event.key)

    def flip(self, deadline=None):
        # 等到目标时刻附近再翻屏。返回翻屏调用结束时的软件时间，
        # 用于核查时序。实际显示时刻取决于设备和垂直同步支持。
        if deadline is not None:
            while perf_counter() < deadline - 0.002:
                list(self.events())
                sleep(min(0.002, max(0, deadline - 0.002 - perf_counter())))
        list(self.events())
        self.pg.display.flip()
        return perf_counter()

    def draw(self, phase, trial):
        """在逻辑画布绘制指定阶段，交由 show() 翻屏呈现。"""

        self.screen.fill(BACKGROUND)
        draw = self.pg.draw
        if phase == "fixation":
            draw.circle(self.screen, BLACK, (512, 384), 4)
            return
        if phase == "memory":
            for x, color in ((392, trial.left_color), (632, trial.right_color)):
                draw.rect(self.screen, COLORS[color], (x - 24, 360, 48, 48))
            return
        if phase == "cue":
            x = 392 if trial.cue_side == "left" else 632
            draw.rect(self.screen, BLACK, (x - 24, 360, 48, 48))
            return
        if trial.task == "recall":
            draw.rect(self.screen, COLORS[trial.probe_color], (488, 360, 48, 48))
            return
        # 搜索目标与干扰项分居屏幕上、下方。每个方框省略一条边来形成缺口。
        target_y = 144 if trial.target_position == "top" else 624
        for y, color, gap in (
            (target_y, trial.target_color, trial.target_gap),
            (768 - target_y, trial.distractor_color, trial.distractor_gap),
        ):
            corners = [(488, y - 24), (536, y - 24), (536, y + 24), (488, y + 24)]
            for i, side in enumerate(("up", "right", "down", "left")):
                if side != gap:
                    draw.line(self.screen, COLORS[color], corners[i], corners[(i + 1) % 4], 8)

    def show(self, phase, trial, deadline=None):
        self.draw(phase, trial)
        return self.flip(deadline)

    def message(self, lines):
        """显示指导语或区块提示，等待空格键继续。"""

        self.screen.fill(BACKGROUND)
        for index, line in enumerate(lines):
            text = self.font.render(line, True, BLACK)
            self.screen.blit(text, text.get_rect(center=(512, 220 + 38 * index)))
        self.flip()
        while True:
            if "space" in list(self.events()):
                return
            sleep(0.01)

    def run_trial(self, trial):
        """依次呈现一个试次，返回软件时间戳和作答结果。"""

        fixation = self.show("fixation", trial)
        memory = self.show("memory", trial, fixation + 0.5)
        offset = self.show("fixation", trial, memory + 1)
        cue = cue_offset = None
        # 实验 2 从记忆阵列消失时算 SOA，实验 1 改从线索出现时算起。
        anchor = offset
        if trial.cue_side:
            cue = self.show("cue", trial, offset + 0.25)
            cue_offset = self.show("fixation", trial, cue + 0.05)
            anchor = cue
        probe = self.show("probe", trial, anchor + trial.soa_frames_60hz / FPS)
        # 按任务筛选有效按键，从作答画面翻屏后开始计时，最长等待 2.5 秒。
        allowed_keys = ("a", "z") if trial.task == "search" else ("n", "m")
        key, rt = "", ""
        while perf_counter() - probe < 2.5:
            pressed = next((key for key in self.events() if key in allowed_keys), "")
            if pressed:
                elapsed = perf_counter() - probe
                if elapsed <= 2.5:
                    key, rt = pressed, round(elapsed * 1000, 3)
                break
            sleep(0.001)
        # 作答或超时后保持空屏 1 秒。在此期间仍可按 Esc 退出。
        self.screen.fill(BACKGROUND)
        end = self.flip()
        while perf_counter() - end < 1:
            list(self.events())
            sleep(0.005)
        timing = {
            name + "_s": round(value - self.origin, 6) if value is not None else ""
            for name, value in {
                "fixation_onset": fixation, "memory_onset": memory,
                "memory_offset": offset, "cue_onset": cue,
                "cue_offset": cue_offset, "probe_onset": probe,
            }.items()
        }
        return {
            **timing, "actual_soa_ms": round((probe - anchor) * 1000, 3),
            "response_key": key, "rt_ms": rt, "correct": int(key == trial.correct_key),
        }


def row_for(trial, args, block, number):
    """组装 CSV 的排程字段，作答数据在试次执行后补充。"""

    # 实验 1 按是否被提示标记匹配项，实验 2 保留记忆项的左右侧。
    item = trial.match_side
    if item and args.experiment == 1:
        item = "cued" if item == trial.cue_side else "uncued"
    return {
        "participant": args.participant, "experiment": args.experiment,
        "mode": args.mode, "seed": args.seed, "block": block, "trial": number,
        **asdict(trial), "item": item,
        "planned_soa_ms": round(trial.soa_frames_60hz * 1000 / FPS, 3),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--experiment", type=int, choices=(1, 2), required=True)
    parser.add_argument("--mode", choices=("demo", "formal"), default="demo")
    parser.add_argument("--participant", default="pilot")
    parser.add_argument("--seed", type=int)
    parser.add_argument("--blocks", type=int)
    parser.add_argument("--first-block", type=int, default=1)
    parser.add_argument("--windowed", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "data")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_-]+", args.participant):
        parser.error("--participant must contain only letters, digits, underscores or hyphens")
    if args.blocks is None:
        args.blocks = 1 if args.mode == "demo" else 30 - args.first_block + 1
    if args.first_block < 1 or args.blocks < 1:
        parser.error("--first-block and --blocks must be positive")
    if args.seed is None:
        args.seed = SystemRandom().randrange(2**32)
    # 仅导出排程时跳过图形库的加载，允许在无显示环境中运行。
    if not args.dry_run:
        try:
            import pygame
        except ImportError:
            parser.exit(1, "Install pygame-ce with: python -m pip install -r requirements.txt\n")
        pygame.init()

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    suffix = "schedule" if args.dry_run else "responses"
    output = args.output_dir / f"exp{args.experiment}_{args.participant}_{stamp}_{suffix}.csv"
    args.output_dir.mkdir(parents=True, exist_ok=True)
    try:
        display = None if args.dry_run else Display(pygame, args)
        with output.open("x", newline="", encoding="utf-8-sig") as handle:
            writer = csv.DictWriter(handle, fieldnames=FIELDS)
            writer.writeheader()
            if display:
                display.message([
                    "Keep looking at the center and remember BOTH colors.",
                    "Search: A = gap at top; Z = gap at bottom.",
                    "Memory: N = either remembered color; M = new color.",
                    "Press Space to start practice. Press Esc to quit.",
                ])
                practice = make_block(args.experiment, Random(f"{args.seed}:practice"), 0, demo=True)
                # 取 12 个搜索和 3 个记忆判断试次。练习使用独立随机种子，
                # 且作答结果不写入正式记录。
                for trial in Random(f"{args.seed}:practice-order").sample(
                    [t for t in practice if t.task == "search"][:12]
                    + [t for t in practice if t.task == "recall"][:3], 15
                ):
                    display.run_trial(trial)
            for block in range(args.first_block, args.first_block + args.blocks):
                if display:
                    display.message([f"Block {block}. Press Space when ready."])
                # 每个区块单独生成随机序列，分天运行也能重建同一排程。
                rng = Random(f"{args.seed}:{args.experiment}:{block}")
                trials = make_block(args.experiment, rng, block - 1, demo=args.mode == "demo")
                for number, trial in enumerate(trials, 1):
                    row = row_for(trial, args, block, number)
                    if display:
                        row.update(display.run_trial(trial))
                    writer.writerow(row)
                    # 每个已写入的试次立即刷新，便于中途退出后保留记录。
                    handle.flush()
            if display:
                display.message(["Session complete. Press Space to exit."])
    except Aborted:
        print("Session stopped. Completed trials are saved.")
    finally:
        if not args.dry_run:
            pygame.quit()
    print(f"Seed: {args.seed}\nCSV: {output}")


if __name__ == "__main__":
    main()
