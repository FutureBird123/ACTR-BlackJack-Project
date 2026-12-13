"""Step 2: how fast does each model adapt when the opponent changes at hand 101?

Compares, in 10-hand blocks, a model whose opponent switched with a model that played
the new opponent all game (same hand numbers). Gap = switched minus control.

Usage (one or more data folders, pooled): python step2.py <data folder> [<data folder> ...]
"""
import sys, os
import numpy as np, pandas as pd

MODELS = ['C', 'D', 'U', 'U0']
SWITCH = {'DefaultToReckless': 'RecklessOnly', 'RecklessToDefault': 'DefaultOnly'}


def load(m, sched):
    parts = []
    for i, folder in enumerate(sys.argv[1:]):
        f = os.path.join(folder, f'{m}vs{sched}.csv')
        if os.path.exists(f):
            x = pd.read_csv(f, keep_default_na=False, usecols=['game', 'hand', 'opponent', 'action', 'outcome'])
            x['game'] += 10000 * i
            parts.append(x)
    if not parts:
        return None
    d = pd.concat(parts, ignore_index=True)
    d['hit'] = (d.action == 'h').astype(int)
    d['win'] = (d.outcome == 'win').astype(int)
    d['block'] = (d.hand - 1) // 10 + 1          # block 11 = hands 101-110
    return d


def per_game_block(d, col):
    """Mean of col for each game x block: one number per game per block."""
    return d.groupby(['block', 'game'])[col].mean().unstack('block')


def gap_table(sw, ct, col):
    a, b = per_game_block(sw, col), per_game_block(ct, col)
    rows = []
    for blk in range(1, 21):
        g = a[blk].mean() - b[blk].mean()
        se = np.sqrt(a[blk].var() / a[blk].count() + b[blk].var() / b[blk].count())
        rows.append((blk, a[blk].mean(), b[blk].mean(), g, se, g / se))
    return pd.DataFrame(rows, columns=['block', 'switched', 'control', 'gap', 'se', 'z'])


def adapted_at(t):
    """First post-switch block from which the gap stays within 2 SE to the end."""
    post = t[t.block > 10].reset_index(drop=True)
    ok = (post.z.abs() <= 2).values
    for i in range(len(ok)):
        if ok[i:].all():
            return int(post.block[i])
    return None


summary, curves = [], []
for m in MODELS:
    for sched, ctrl in SWITCH.items():
        sw, ct = load(m, sched), load(m, ctrl)
        if sw is None or ct is None:
            continue
        # sanity: before the switch, the switched run and the control of the OLD opponent are the same condition
        old_ctrl = load(m, 'DefaultOnly' if sched.startswith('Default') else 'RecklessOnly')
        pre_gap = sw[sw.hand <= 100].hit.mean() - old_ctrl[old_ctrl.hand <= 100].hit.mean()
        fresh = ct[ct.hand <= 100]                    # a fresh model meeting the new opponent
        for col in ['hit', 'win']:
            t = gap_table(sw, ct, col)
            t.insert(0, 'measure', col); t.insert(0, 'schedule', sched); t.insert(0, 'model', m)
            curves.append(t)
            if col == 'hit':
                h = t
            else:
                w = t
        summary.append(dict(
            model=m, schedule=sched, games=sw.game.nunique(),
            pre_switch_hit_gap=pre_gap,
            hit_gap_101_110=h.gap[10], z_101_110=h.z[10],
            hit_gap_121_130=h.gap[12], z_121_130=h.z[12],
            hit_gap_191_200=h.gap[19], z_191_200=h.z[19],
            win_gap_101_130=w.gap[10:13].mean(), win_gap_101_200=w.gap[10:].mean(),
            adapted_block=adapted_at(h),
            win_switched_101_200=sw[sw.hand > 100].win.mean(),
            win_fresh_1_100=fresh.win.mean(),
            win_steady_101_200=ct[ct.hand > 100].win.mean()))

out = sys.argv[1]
s = pd.DataFrame(summary)
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 30)
print(s.round(3).to_string(index=False))
c = pd.concat(curves, ignore_index=True)
s.to_csv(os.path.join(out, 'step2_summary.csv'), index=False)
c.to_csv(os.path.join(out, 'step2_blocks.csv'), index=False)
print('\nhit-rate gap by block after the switch (switched minus control):')
p = c[(c.measure == 'hit') & (c.block > 10)].pivot_table(index=['model', 'schedule'], columns='block', values='gap')
print((p * 100).round(1).to_string())
