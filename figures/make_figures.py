"""Make the meeting figures from the result CSVs.
Usage: python make_figures.py <data folder> <output folder>
<data folder> must contain sweeps/ and utility/ as in the package."""
import sys, os, numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt

DATA, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
INK, INK2, GRID, SURF = '#0b0b0b', '#52514e', '#e4e3df', '#fcfcfb'
BLUE, ORANGE, GRAY = '#2a78d6', '#eb6834', '#9a9893'
plt.rcParams.update({'font.size': 12, 'axes.edgecolor': GRID, 'axes.labelcolor': INK2, 'xtick.color': INK2,
    'ytick.color': INK2, 'axes.spines.top': False, 'axes.spines.right': False, 'figure.facecolor': SURF,
    'axes.facecolor': SURF, 'savefig.facecolor': SURF, 'axes.grid': True, 'grid.color': GRID, 'grid.linewidth': .8,
    'axes.axisbelow': True, 'axes.titlesize': 14, 'axes.titleweight': 'bold', 'axes.titlecolor': INK, 'axes.titlelocation': 'left'})

def sweep(name):
    d = pd.read_csv(f'{DATA}/sweeps/{name}.csv'); w = d.wins / 100
    return dict(win=w.mean(), se=w.std(ddof=1)/np.sqrt(len(d)), fail=d.failures.mean(), hits=d.hits.mean(), busts=d.model_busts.mean())

def note(fig, text):
    fig.text(0.01, 0.01, text, fontsize=9.5, color=INK2, ha='left', va='bottom')

def save(fig, name):
    fig.savefig(f'{OUT}/{name}.png', dpi=200); plt.close(fig)

# 1. Four conditions
C, D = sweep('sweep_rt-60'), sweep('sweep_D')
labels = ['A\nno feedback', 'B\npartial', 'C\n+ bust lesson', 'D\n+ hit-lose lesson']
vals = [0.334, 0.325, C['win'], D['win']]
fig, ax = plt.subplots(figsize=(10, 5.6)); fig.subplots_adjust(top=.84, bottom=.2, left=.08, right=.97)
ax.bar(range(4), vals, width=.55, color=[GRAY, GRAY, BLUE, GRAY], zorder=3)
for i, v in enumerate(vals): ax.text(i, v + .008, f'{v:.3f}', ha='center', color=INK, fontsize=12, fontweight='bold' if i == 2 else 'normal')
ax.axhline(.46, color=INK2, ls='--', lw=1); ax.text(3.45, .463, 'best possible ≈ 0.46', ha='right', va='bottom', color=INK2, fontsize=10)
ax.set_xticks(range(4), labels); ax.set_ylim(0, .5); ax.set_ylabel('Win rate'); ax.grid(axis='x', visible=False)
fig.suptitle('Win rate peaks at C: a lesson helps only when the outcome supports it', x=.08, ha='left', fontsize=15, fontweight='bold', color=INK)
fig.text(.08, .875, 'Win rate per model, 500 games of 100 hands each (SE ≈ 0.002)', color=INK2, fontsize=11)
note(fig, 'A and B: earlier 500-game runs. C and D: harness runs (sweep_rt-60.csv, sweep_D.csv).')
save(fig, '1_conditions')

# 2. Retrieval threshold
rts = ['-60', '-10', '-8', '-7', '-5', '0']; R = [sweep(f'sweep_rt{r}') for r in rts]
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 5.4)); fig.subplots_adjust(top=.8, bottom=.17, left=.07, right=.98, wspace=.25)
x = range(len(rts))
a1.plot(x, [r['fail'] for r in R], color=BLUE, lw=2, marker='o', ms=8, zorder=3)
a1.set_xticks(x, [f':rt {r}' for r in rts]); a1.set_ylim(0, 105); a1.set_ylabel('Retrieval failures (% of hands)')
a1.set_title('Raising :rt makes recall fail…', fontsize=13)
for i in (1, 4): a1.annotate(f"{R[i]['fail']:.0f}%", (i, R[i]['fail']), textcoords='offset points', xytext=(10, -4), color=INK, fontsize=11)
a2.errorbar(x, [r['win'] for r in R], yerr=[1.96*r['se'] for r in R], color=BLUE, lw=2, marker='o', ms=8, capsize=4, zorder=3)
a2.axhline(.334, color=INK2, ls='--', lw=1); a2.text(-.1, .3325, 'always stay (Model A) = 0.334', ha='left', va='top', color=INK2, fontsize=10)
a2.set_xticks(x, [f':rt {r}' for r in rts]); a2.set_ylim(.32, .39); a2.set_ylabel('Win rate')
a2.set_title('…and the model slides to always-stay', fontsize=13)
a2.annotate(f"{R[0]['win']:.3f}", (0, R[0]['win']), textcoords='offset points', xytext=(10, 2), color=INK, fontsize=11)
a2.annotate(f"{R[4]['win']:.3f}", (4, R[4]['win']), textcoords='offset points', xytext=(-48, 6), color=INK, fontsize=11)
fig.suptitle('Only the retrieval threshold changes Model C: every failed recall becomes a stay', x=.07, ha='left', fontsize=15, fontweight='bold', color=INK)
fig.text(.07, .865, 'Model C, 500 games per setting; error bars = 95% CI', color=INK2, fontsize=11)
save(fig, '2_retrieval_threshold')

# 3. Noise and mismatch penalty
A_ = [sweep('sweep_ans0.1'), C, sweep('sweep_ans0.4')]; M_ = [sweep('sweep_mp5'), C, sweep('sweep_mp20')]
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 5.2), sharey=True); fig.subplots_adjust(top=.78, bottom=.14, left=.07, right=.98, wspace=.12)
for ax, S, lab, t in [(a1, A_, [':ans 0.1', ':ans 0.2\n(Model C)', ':ans 0.4'], 'Activation noise (:ans)'),
                      (a2, M_, [':mp 5', ':mp 10\n(Model C)', ':mp 20'], 'Mismatch penalty (:mp)')]:
    ax.errorbar(range(3), [s['win'] for s in S], yerr=[1.96*s['se'] for s in S], fmt='o', color=BLUE, ms=9, capsize=5, lw=2, zorder=3)
    for i, s in enumerate(S): ax.text(i + .1, s['win'], f"{s['win']:.3f}", va='center', color=INK, fontsize=11)
    ax.set_xticks(range(3), lab); ax.set_xlim(-.5, 2.6); ax.set_title(t, fontsize=13); ax.grid(axis='x', visible=False)
a1.set_ylim(.36, .40); a1.set_ylabel('Win rate')
fig.suptitle('Noise and similarity weighting have no reliable effect', x=.07, ha='left', fontsize=15, fontweight='bold', color=INK)
fig.text(.07, .845, 'Model C at :rt −60, one parameter changed at a time; 500 games each; error bars = 95% CI', color=INK2, fontsize=11)
save(fig, '3_noise_and_mismatch')

# utility helpers
def hands(name): return pd.read_csv(f'{DATA}/utility/{name}.csv', keep_default_na=False)
def repeat_table(d):
    rows = []
    for gid, x in d.groupby('game'):
        x = x.reset_index(drop=True); bi = x.index[x.bust != ''].tolist()
        for a, b in zip(bi, bi[1:]):
            seg = x.loc[a+1:b-1]; w = seg.index[seg.outcome == 'win'].tolist(); f = (w[0]-a) if w else None
            cat = 'No win yet' if f is None else ('Win on the\nnext hand' if f == 1 else ('Win within\n2–3 hands' if f <= 3 else 'First win after\n4+ hands'))
            rows.append(dict(cat=cat, repeat=int(x.bust[a] == x.bust[b])))
    return pd.DataFrame(rows).groupby('cat').repeat.agg(['mean', 'size'])
order = ['Win on the\nnext hand', 'Win within\n2–3 hands', 'No win yet', 'First win after\n4+ hands']
H = {(m, e): hands(f'hands_{m}' + ('' if e == 5 else f'_egs{e}')) for m in ['U', 'U0'] for e in [2.5, 5, 10]}
T = {k: repeat_table(v) for k, v in H.items()}

# 4. Win-stay lose-shift at egs 5
tu, t0 = T[('U', 5)].loc[order], T[('U0', 5)].loc[order]
fig, ax = plt.subplots(figsize=(11, 5.8)); fig.subplots_adjust(top=.82, bottom=.2, left=.08, right=.97)
xi, w = np.arange(4), .36
ax.bar(xi - w/2 - .01, tu['mean'], w, color=BLUE, label='Utility learning (U)', zorder=3)
ax.bar(xi + w/2 + .01, t0['mean'], w, color=GRAY, label='Random choice (U0)', zorder=3)
for i in range(4):
    ax.text(i - w/2 - .01, tu['mean'].iat[i] + .015, f"{tu['mean'].iat[i]*100:.0f}%", ha='center', color=INK, fontsize=12, fontweight='bold')
    ax.text(i + w/2 + .01, t0['mean'].iat[i] + .015, f"{t0['mean'].iat[i]*100:.0f}%", ha='center', color=INK2, fontsize=11)
ax.set_xticks(xi, order); ax.set_ylim(0, 1); ax.set_yticks([0, .25, .5, .75, 1], ['0%', '25%', '50%', '75%', '100%'])
ax.set_ylabel('Same choice as at the previous bust'); ax.grid(axis='x', visible=False)
ax.legend(loc='upper right', frameon=False)
fig.suptitle('Win-stay, lose-shift: a quick win keeps the bust choice, a long dry spell changes it', x=.08, ha='left', fontsize=15, fontweight='bold', color=INK)
fig.text(.08, .875, 'At each bust the model picks "cautious" (learn stay) or "persist" (learn hit). Grouped by what happened after the previous bust. :egs 5, 500 games', color=INK2, fontsize=10.5)
note(fig, f"Busts per group (U): " + ', '.join(f"{c.replace(chr(10), ' ')} {n:,}" for c, n in zip(order, tu['size'])))
save(fig, '4_win_stay_lose_shift')

# 5. Robust across noise
eg = [2.5, 5, 10]
fig, ax = plt.subplots(figsize=(10, 5.6)); fig.subplots_adjust(top=.82, bottom=.13, left=.09, right=.8)
q = [T[('U', e)].loc[order[0], 'mean'] for e in eg]; s = [T[('U', e)].loc[order[3], 'mean'] for e in eg]
z = [np.mean([T[('U0', e)].loc[c, 'mean'] for c in order]) for e in eg]
ax.plot(eg, q, color=BLUE, lw=2, marker='o', ms=8, zorder=3); ax.plot(eg, s, color=ORANGE, lw=2, marker='o', ms=8, zorder=3)
ax.plot(eg, z, color=GRAY, lw=2, ls='--', marker='o', ms=7, zorder=3)
ax.text(10.4, q[-1], 'U: win on the next hand', color=INK, va='center', fontsize=11)
ax.text(10.4, s[-1] - .015, 'U: first win after 4+ hands', color=INK, va='center', fontsize=11)
ax.text(10.4, z[-1] + .02, 'U0: random choice', color=INK2, va='center', fontsize=11)
for xx, yy in zip(eg, q): ax.text(xx, yy + .025, f'{yy*100:.0f}%', ha='center', color=INK, fontsize=10.5)
for xx, yy, zz in zip(eg, s, z): ax.text(xx, yy + (.025 if yy > zz else -.05), f'{yy*100:.0f}%', ha='center', color=INK, fontsize=10.5)
ax.set_xticks(eg, [':egs 2.5', ':egs 5', ':egs 10']); ax.set_xlim(1.8, 10.3); ax.set_ylim(.3, 1)
ax.set_yticks([.3, .5, .7, .9], ['30%', '50%', '70%', '90%']); ax.set_ylabel('Same choice as at the previous bust')
fig.suptitle('The pattern holds at every noise level; less noise makes it stronger', x=.09, ha='left', fontsize=15, fontweight='bold', color=INK)
fig.text(.09, .875, 'Utility-choice noise (:egs) at half, the chosen, and double value; 500 games each', color=INK2, fontsize=11)
save(fig, '5_noise_sensitivity')

# 6. Policy spread
def per_game_hits(d): return d.groupby('game').apply(lambda x: (x.act == 'h').sum())
hu, h0 = per_game_hits(H[('U', 5)]), per_game_hits(H[('U0', 5)])
fig, ax = plt.subplots(figsize=(10, 5.6)); fig.subplots_adjust(top=.82, bottom=.18, left=.08, right=.97)
bins = np.arange(30, 102, 3)
ax.hist(h0, bins=bins, color=GRAY, alpha=.55, label=f'Random choice (U0): SD {h0.std():.1f}', zorder=3)
ax.hist(hu, bins=bins, histtype='step', color=BLUE, lw=2.2, label=f'Utility learning (U): SD {hu.std():.1f}', zorder=4)
ax.set_xlabel('Hands where the model hit, per game of 100'); ax.set_ylabel('Games'); ax.grid(axis='x', visible=False)
ax.legend(frameon=False, loc='upper left')
sd = {e: (per_game_hits(H[('U', e)]).std(), per_game_hits(H[('U0', e)]).std()) for e in eg}
fig.suptitle('Games develop different styles: hit counts spread wider with learning', x=.08, ha='left', fontsize=15, fontweight='bold', color=INK)
fig.text(.08, .875, f'Per-game hit counts, :egs 5, 500 games each. Same average win rate (0.365 vs 0.367).', color=INK2, fontsize=11)
note(fig, 'Hit-count SD, U vs U0: ' + '; '.join(f':egs {e}: {a:.1f} vs {b:.1f}' for e, (a, b) in sd.items()) + '. Win rate does not reliably spread wider.')
save(fig, '6_policy_spread')
print('done')
