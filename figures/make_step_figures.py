"""Figures for Steps 1-3. Usage: python make_step_figures.py <actr folder> <output folder>"""
import sys, os
import numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

root, out = sys.argv[1], sys.argv[2]
INK, INK2, GRID, SURF = '#0b0b0b', '#52514e', '#e4e3df', '#fcfcfb'
COL = {'C': '#2a78d6', 'D': '#eb6834', 'U': '#1baf7a', 'U0': '#eda100', 'B': '#9a9893'}
plt.rcParams.update({'font.size': 12, 'axes.edgecolor': GRID, 'axes.labelcolor': INK2, 'xtick.color': INK2,
    'ytick.color': INK2, 'axes.spines.top': False, 'axes.spines.right': False, 'figure.facecolor': SURF,
    'axes.facecolor': SURF, 'savefig.facecolor': SURF, 'axes.grid': True, 'grid.color': GRID, 'grid.linewidth': .8,
    'axes.axisbelow': True, 'axes.titlesize': 13, 'axes.titleweight': 'bold', 'axes.titlecolor': INK, 'axes.titlelocation': 'left'})

def header(fig, title, sub, note):
    fig.suptitle(title, x=.06, ha='left', fontsize=15, fontweight='bold', color=INK)
    fig.text(.06, .885, sub, color=INK2, fontsize=11)
    fig.text(.06, .015, note, fontsize=9.5, color=INK2, ha='left', va='bottom')

# ---------------------------------------------------------------- Step 1
s1 = pd.read_csv(os.path.join(root, 'step1/results/step1_summary.csv'))
opps = ['cautious', 'default', 'aggressive', 'reckless']
labels = ['Cautious\n(hits on 12 or less)', 'Default\n(14 or less)', 'Aggressive\n(16 or less)', 'Reckless\n(always hits)']
fig, ax = plt.subplots(figsize=(11, 6.2)); fig.subplots_adjust(top=.80, bottom=.2, left=.09, right=.97)
w = .24
for k, m in enumerate(['C', 'D', 'U']):
    v = [s1[(s1.model == m) & (s1.opponent == o)].position.iloc[0] for o in opps]
    xs = np.arange(4) + (k - 1) * w
    ax.bar(xs, v, width=w - .03, color=COL[m], label=f'Model {m}', zorder=3)
    for x, y in zip(xs, v):
        y = 0.0 if abs(y) < .005 else y
        ax.text(x, y + (.02 if y >= 0 else -.02), '0.00' if y == 0 else f'{y:+.2f}', ha='center', va='bottom' if y >= 0 else 'top', fontsize=9.5, color=INK)
ax.axhline(0, color=INK, lw=1.2, zorder=4)
ax.text(3.5, .01, 'always stay', ha='right', va='bottom', fontsize=10, color=INK2)
ax.set_xticks(range(4)); ax.set_xticklabels(labels); ax.set_ylim(-.85, .6)
ax.set_ylabel('Position: 0 = always stay, 1 = best play')
ax.legend(loc='upper right', frameon=False, ncol=3)
header(fig, 'Against the reckless opponent, every model does worse than always staying',
       'Step 1: where each model\'s win rate sits between always-stay and best play, per opponent',
       '1,000 games of 100 hands per bar. Win rates for C: 0.411, 0.381, 0.385, 0.545 (always stay: 0.340, 0.336, 0.369, 0.559).')
fig.savefig(os.path.join(out, '7_step1_opponents.png'), dpi=200); plt.close(fig)

# ---------------------------------------------------------------- Step 2
bl = pd.read_csv(os.path.join(root, 'step2/results/step2_blocks.csv'))
ex = pd.read_csv(os.path.join(root, 'step2/results/step2_extra.csv'))
fig, axes = plt.subplots(1, 2, figsize=(12, 5.8), sharey=True); fig.subplots_adjust(top=.80, bottom=.17, left=.08, right=.97, wspace=.08)
for ax, sched, title in [(axes[0], 'DefaultToReckless', 'Default → reckless'), (axes[1], 'RecklessToDefault', 'Reckless → default')]:
    ends = []
    for m in ['C', 'D', 'U']:
        t = bl[(bl.model == m) & (bl.schedule == sched) & (bl.measure == 'hit') & (bl.block > 10)]
        need = ex[(ex.model == m) & (ex.schedule == sched)].needed_change.iloc[0]
        y = 100 * t.gap.values / need
        ax.plot(range(1, 11), y, color=COL[m], lw=2.2, marker='o', ms=5, label=f'Model {m}', zorder=3)
        ends.append((y[-1], m))
    # end labels, nudged apart so they never overlap
    ends.sort(); pos = []
    for v, m in ends:
        p = v if not pos or v - pos[-1] >= 7 else pos[-1] + 7
        pos.append(p); ax.text(10.25, p, f'{m} {v:.0f}%', va='center', fontsize=10, color=COL[m], fontweight='bold')
    ax.axhline(0, color=INK, lw=1.2); ax.set_title(title); ax.set_xlim(.5, 11.5); ax.set_ylim(-10, 115)
    ax.set_xticks(range(1, 11)); ax.set_xticklabels([f'{10*i-9}-\n{10*i}' for i in range(1, 11)], fontsize=9)
    ax.set_xlabel('Hands after the switch')
axes[0].set_ylabel('Change in hit rate still missing (%)'); axes[1].legend(loc='upper right', frameon=False)
header(fig, 'After the opponent changes, the models adapt slowly',
       'Step 2: share of the needed change in hit rate not yet made, in 10-hand blocks after the switch at hand 101',
       '1,000 games of 200 hands per line. 0% = plays like a model that met the new opponent from the start. Block SE ≈ 8 percentage points (C, U), 14 (D).')
fig.savefig(os.path.join(out, '8_step2_adaptation.png'), dpi=200); plt.close(fig)

# ---------------------------------------------------------------- Step 3
wm = pd.read_csv(os.path.join(root, 'step3/results/step3_win_matrix.csv'), index_col=0)
M = ['C', 'D', 'U0', 'U', 'B']; wm = wm.loc[M, M]
fig, ax = plt.subplots(figsize=(9, 7)); fig.subplots_adjust(top=.80, bottom=.12, left=.14, right=.92)
cmap = LinearSegmentedColormap.from_list('b', ['#cde2fb', '#2a78d6', '#104281'])
ax.imshow(wm.values, cmap=cmap, vmin=.38, vmax=.52); ax.grid(False)
for i in range(5):
    for j in range(5):
        v = wm.values[i, j]
        ax.text(j, i, f'{v:.3f}', ha='center', va='center', fontsize=12, color='white' if v > .465 else INK,
                fontweight='bold' if i == j else 'normal')
ax.set_xticks(range(5)); ax.set_xticklabels([f'vs {m}' for m in M]); ax.set_yticks(range(5)); ax.set_yticklabels([f'Model {m}' for m in M])
ax.tick_params(length=0); [s.set_visible(False) for s in ax.spines.values()]
header(fig, 'Head to head, C beats every model and B loses to every model',
       'Step 3: win rate of the row model against the column model (both learning)',
       '1,000 games of 100 hands per pairing, SE ≈ 0.002. Bold = self-play. Against the default rule the same models win only 0.36-0.38.')
fig.savefig(os.path.join(out, '9_step3_model_vs_model.png'), dpi=200); plt.close(fig)
print('ok')
