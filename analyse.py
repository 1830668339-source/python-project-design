import pandas as pd
import glob
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
import os

# ================= 0. 全局设置 =================
# 使用纯英文标签，不需要设置中文字体，绝对不乱码
sns.set_theme(style="ticks")

# ================= 1. 读取与预处理数据 =================
print("Loading data...")
file_list = glob.glob('sub_*.csv')
if not file_list:
    print("No data files (sub_*.csv) found!")
    exit()

all_data = []
for file in file_list:
    df = pd.read_csv(file)
    all_data.append(df)

data = pd.concat(all_data, ignore_index=True)
print(f"Successfully loaded {len(file_list)} files, total trials: {len(data)}")

data['rt'] = pd.to_numeric(data['rt'], errors='coerce')

# ================= 2. 计算正确率 =================
search_all = data[data['trial_type'] == 'search']
memory_all = data[data['trial_type'] == 'memory']

search_acc = search_all['acc'].mean()
memory_acc = memory_all['acc'].mean()

# ================= 3. 计算反应时 =================
search_rt_data = search_all.copy()
search_rt_data = search_rt_data.dropna(subset=['rt'])

valid_rt_data = search_rt_data[
    (search_rt_data['acc'] == 1) & 
    (search_rt_data['rt'] > 0.2) & 
    (search_rt_data['rt'] < 2.5)
].copy()

subject_means = valid_rt_data.groupby(['participant', 'match_type'])['rt'].mean().reset_index()
pivot_data = subject_means.pivot(index='participant', columns='match_type', values='rt')

if 'distractor' in pivot_data.columns and 'none' in pivot_data.columns:
    pivot_data['Capture_Effect'] = pivot_data['distractor'] - pivot_data['none']
    t_cap, p_cap = stats.ttest_1samp(pivot_data['Capture_Effect'].dropna(), 0)
else:
    p_cap = float('nan')

# ================= 4. 开始绘图 =================
fig, ax = plt.subplots(figsize=(10, 6))

colors = {'target': '#4C72B0', 'distractor': '#C44E52', 'none': '#55A868'}
df_melted = pivot_data[['target', 'distractor', 'none']].melt(var_name='Condition', value_name='RT')

# 修改了这里，确保顺序和标签
sns.barplot(data=df_melted, x='Condition', y='RT', 
            order=['target', 'distractor', 'none'],
            palette=colors, capsize=0.1, errcolor='black', errwidth=2, alpha=0.6, ax=ax)

sns.stripplot(data=df_melted, x='Condition', y='RT', 
              order=['target', 'distractor', 'none'],
              color='black', size=6, alpha=0.7, jitter=True, ax=ax)

# 图表标签全部换成英文
ax.set_ylabel("Reaction Time (s)", fontsize=14)
ax.set_xlabel("Match Condition", fontsize=14)
ax.set_title("Search RT across Match Conditions", fontsize=16, pad=20)

# 左上角文本框换成英文
text_str = (f"Accuracy (incl. omissions)\n"
            f"Search: {search_acc * 100:.1f}%\n"
            f"Memory: {memory_acc * 100:.1f}%")
props = dict(boxstyle='round,pad=0.5', facecolor='white', alpha=0.9, edgecolor='gray')
ax.text(0.05, 0.90, text_str, transform=ax.transAxes, fontsize=14,
        verticalalignment='top', bbox=props, linespacing=1.5)

y_max = df_melted['RT'].max()
ax.set_ylim(0, y_max * 1.3 if pd.notna(y_max) else 2)

if pd.notna(p_cap) and p_cap < 0.05:
    x1, x2 = 1, 2
    y, h, col = df_melted['RT'].max() + 0.1, 0.05, 'black'
    ax.plot([x1, x1, x2, x2], [y, y+h, y+h, y], lw=1.5, c=col)
    ax.text((x1+x2)*.5, y+h, f"p = {p_cap:.3f} *", ha='center', va='bottom', color=col, fontsize=12)

plt.tight_layout()

# ================= 5. 保存与打印结果 =================
plt.savefig('Behavioral_Results.png', dpi=300, bbox_inches='tight')
plt.show()

print("\n================ Data Analysis Summary ================")
print(f"Search Accuracy: {search_acc*100:.2f}%")
print(f"Memory Accuracy: {memory_acc*100:.2f}%")
print(f"Valid Search Trials: {len(valid_rt_data)}")
print("\n--- Mean Reaction Time (s) ---")
print(pivot_data[['target', 'distractor', 'none']].mean().round(3))
print(f"\nCapture Effect (Distractor - None): {pivot_data['Capture_Effect'].mean():.3f} s")
print(f"Capture Effect t-test: t = {t_cap:.2f}, p = {p_cap:.4f}")

if 'target' in pivot_data.columns and 'none' in pivot_data.columns:
    t_tar, p_tar = stats.ttest_rel(pivot_data['target'].dropna(), pivot_data['none'].dropna())
    print(f"Target vs None: t = {t_tar:.2f}, p = {p_tar:.4f}")

print(f"\nPlot saved to: {os.path.abspath('Behavioral_Results.png')}")
print("=======================================================")