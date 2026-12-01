# python-project-design

a homework for python project design lesson

## 项目介绍

本项目用 Python 复现论文 *Visual working memory guides attention rhythmically in humans* 的两个行为实验。被试先记住左右两个颜色，再完成视觉搜索或颜色记忆判断。实验 1 在记忆保持期间呈现回溯线索，实验 2 跳过线索。搜索任务记录被试判断目标缺口方向的反应时，用于比较记忆颜色出现在搜索目标或干扰项上时，两种条件下的反应差异。

## 代码导览

| 文件 | 主要内容 |
| --- | --- |
| [design.py](design.py) | 定义刺激颜色和 SOA 时间点。用 `Trial` 保存单个试次的配置，用 `make_block()` 分配搜索与记忆试次并打乱顺序。 |
| [run_experiment.py](run_experiment.py) | 读取命令行参数，调用 `make_block()` 生成排程。由 `Display` 绘制画面并采集按键，再将试次条件和执行结果写入 CSV。 |
| [requirements.txt](requirements.txt) | 声明图形呈现和键盘采集所用的 `pygame-ce` 依赖。 |

### 一条试次如何生成和保存

1. `make_block()` 确定试次类型、左右记忆颜色、线索位置、刺激匹配条件和正确按键。正式模式每区块包含 120 个搜索试次和 30 个记忆试次。
2. `Display.run_trial()` 按排程呈现注视点、记忆阵列和作答画面。实验 1 的 SOA 从回溯线索出现算起，实验 2 从记忆阵列消失算起。
3. `row_for()` 生成试次的排程字段，主程序补上按键、反应时、正确率和软件时间戳，再将 CSV 保存到 `data/`。使用 `--dry-run` 时只导出排程。

原文图 1–4 展示了两个实验的流程和行为结果。 [论文全文](https://elifesciences.org/articles/108017)
