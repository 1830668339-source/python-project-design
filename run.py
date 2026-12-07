from psychopy import visual, core, event, gui
from trial import generate_conditions, run_one_trial
import os
import csv
from datetime import datetime


def main():
    # ---------- 1. 弹窗获取被试信息 ----------
    exp_info = {'participant': '', 'session': '01'}
    dlg = gui.DlgFromDict(dictionary=exp_info, title='实验信息 (Study 2)')
    if not dlg.OK:
        core.quit()  # 用户点击了取消或关闭窗口
        
    sub_id = exp_info['participant']
    session_id = exp_info['session']
    
    # 生成结果文件名 (例如: sub_01_ses_01_20261024_1530.csv)
    time_str = datetime.now().strftime("%Y%m%d_%H%M")
    filename = f"sub_{sub_id}_{session_id}.csv"


    # ---------- 2. 窗口与颜色池 ----------
    colors = {
        "red": "red", "green": "green", "blue": "blue",
        "yellow": "yellow", "purple": "purple", "orange": "orange"
    }
    color_names = list(colors.keys())

    win = visual.Window(
        size=(1024, 768), 
        color="gray", 
        units="pix", 
        fullscr=True
    )

    # 统一设置指导语的字体大小和颜色
    text_color = 'white'
    text_height = 35
    
    # ================= 指导语 第 1 页 =================
    inst_text_1 = (
        "欢迎参加实验！\n\n"
        "首先，屏幕中央会出现两个彩色方块，请尽力记住它们的颜色。\n\n"
        "方块消失后，屏幕会呈现一个搜索任务：\n"
        "你会看到上下两个带缺口的方块。\n\n"
        "【任务要求】\n"
        "请快速寻找“缺口朝上或朝下”的方块（目标）。\n"
        "忽略“缺口朝左或朝右”的方块（干扰）。\n\n"
        "【按键反应】\n"
        "如果目标缺口朝上，请按 键盘上的 【1】 键\n"
        "如果目标缺口朝下，请按 键盘上的 【2】 键\n\n"
        "按 空格键 继续阅读下一页"
    )
    msg1 = visual.TextStim(win, text=inst_text_1, color=text_color, height=text_height, alignText='center', wrapWidth=800)
    msg1.draw()
    win.flip()
    event.waitKeys(keyList=['space'])

    # ================= 指导语 第 2 页 =================
    inst_text_2 = (
        "除了搜索任务外，\n"
        "部分试次会呈现一个颜色回忆任务。\n\n"
        "屏幕中央会出现一个颜色方块。\n"
        "请判断该颜色是否是刚才让你记住的两个颜色之一。\n\n"
        "【按键反应】\n"
        "如果是记忆中的颜色，请按 键盘上的 【3】 键\n"
        "如果不是记忆中的颜色，请按 键盘上的 【4】 键\n\n"
        "搜索任务和回忆任务会随机交替出现。\n"
        "请在整个实验过程中保持专注，\n"
        "并尽量又快又准地做出反应！\n\n"
        "按 空格键 开始正式实验"
    )
    msg2 = visual.TextStim(win, text=inst_text_2, color=text_color, height=text_height, alignText='center', wrapWidth=800)
    msg2.draw()
    win.flip()
    event.waitKeys(keyList=['space'])
    
    # ---------- 3. 生成试次条件 ----------
    # 生成 120 个搜索试次 + 30 个记忆试次，并整体打乱
    conditions = generate_conditions(color_names, n_search=120, n_memory=30)

    # ---------- 4. 准备记录列表 ----------
    results = []

    # ---------- 5. 正式运行实验 ----------
    for i, cond in enumerate(conditions):
        # 每次进入新 trial 前，检查是否有强制退出信号（Esc键）
        # 注意：这里只监听 Esc，不会影响 trial.py 里的正常按键
        if 'escape' in event.getKeys(keyList=['escape']):
            print("\n[警告] 主试按下了 Esc 键，实验提前终止！")
            experiment_aborted = True
            break  # 跳出循环，不再执行后续 trial

        # 在终端打印当前进度，方便主试监控
        print(f"Trial {i+1}/{len(conditions)}: {cond.trial_type} - SOA {cond.soa}ms")
        
        # 运行单试次，获取记录
        record = run_one_trial(win, cond, colors)
        
        # 补充被试和试次信息
        record['participant'] = sub_id
        record['session'] = session_id
        record['trial_num'] = i + 1
        
        results.append(record)

        # 中途休息 (跑完 75 个试次后休息)
        if i == 74:
            rest_msg = visual.TextStim(win, text="已完成一半\n\n休息一下\n\n按空格键继续", 
                                       color="white", height=40, alignText='center')
            rest_msg.draw()
            win.flip()
            event.waitKeys(keyList=['space'])

    # ---------- 6. 保存数据 ----------
    # 实验结束提示
    end_msg = visual.TextStim(win, text="实验已结束\n\n感谢您的参与！", 
                              color="white", height=40, alignText='center')
    end_msg.draw()
    win.flip()
    core.wait(2.0)
    win.close()

    # 定义 CSV 的表头字段 (顺序决定了 Excel 里的列顺序)
    fieldnames = [
        'participant', 'session', 'trial_num', 'trial_type', 'soa', 
        'match_type', 'match_side', 'target_gap', 'distractor_gap', 
        'correct_key', 'rt', 'acc', 'response'
    ]
    
    # 写入文件
    with open(filename, mode='w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(results)
        
    print(f"\n================ 数据保存成功 ================")
    print(f"文件位置: {os.path.abspath(filename)}")
    print(f"==============================================")
    
    core.quit()


if __name__ == "__main__":
    main()