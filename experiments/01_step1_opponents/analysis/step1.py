"""Step 1 summary: one row per model x opponent.
Usage (one or more data folders, pooled): python step1.py <data folder> [<data folder> ...]
"""
import sys, glob, os
import numpy as np, pandas as pd

def load(m, o):
    """Read one model x opponent from every data folder given, games renumbered so they stay distinct."""
    parts = []
    for i, folder in enumerate(sys.argv[1:]):
        if not os.path.exists(os.path.join(folder, f'{m}vs{o.capitalize()}.csv')):
            continue                      # this run was not done; skip it
        x = pd.read_csv(os.path.join(folder, f'{m}vs{o.capitalize()}.csv'), keep_default_na=False)
        x['game'] += 10000 * i
        parts.append(x)
    return pd.concat(parts, ignore_index=True) if parts else None


# exact reference values per opponent (opt.py): always stay, optimal play
REF = {'cautious': (0.340, 0.495), 'default': (0.336, 0.458),
       'aggressive': (0.369, 0.452), 'reckless': (0.559, 0.623)}
OPP = ['cautious', 'default', 'aggressive', 'reckless']
MOD = ['B', 'C', 'D', 'U', 'U0']

def wsls(d):
    """P(same bust choice as at the previous bust), overall and by when the first win came."""
    rows = []
    for _, g in d.groupby('game'):
        busts = g.index[g.lesson.str.startswith('results-bust-')]
        for prev, cur in zip(busts[:-1], busts[1:]):
            between = g.loc[prev + 1:cur - 1]
            wins = between.index[between.outcome == 'win']
            gap = (wins[0] - prev) if len(wins) else None
            grp = 'none' if gap is None else 'next' if gap == 1 else '2-3' if gap <= 3 else '4+'
            rows.append((grp, g.at[prev, 'lesson'] == g.at[cur, 'lesson']))
    r = pd.DataFrame(rows, columns=['grp', 'same'])
    return r.same.mean(), r[r.grp == 'next'].same.mean(), r[r.grp == '4+'].same.mean(), len(r)

out = []
for m in MOD:
    for o in OPP:
        d = load(m, o)
        if d is None:
            continue
        g = d.groupby('game')
        wins = g.outcome.apply(lambda s: (s == 'win').sum())
        hits = g.action.apply(lambda s: (s == 'h').sum())
        busts = g.mresult.apply(lambda s: (s == 'bust').sum())
        ties = g.outcome.apply(lambda s: (s == 'tie').sum())
        fails = g.failed.sum()
        stay, best = REF[o]
        w = wins.mean() / 100
        row = dict(model=m, opponent=o, win=w, se=wins.std() / 100 / np.sqrt(len(wins)),
                   position=(w - stay) / (best - stay), hits=hits.mean(), hits_sd=hits.std(),
                   busts=busts.mean(), ties=ties.mean(), fails=fails.mean())
        if m in ('U', 'U0'):
            row['repeat'], row['rep_next'], row['rep_4plus'], row['n_pairs'] = wsls(d)
        out.append(row)
t = pd.DataFrame(out)
pd.set_option('display.width', 200)
print(t.round(3).to_string(index=False))
t.to_csv(os.path.join(sys.argv[1], 'step1_summary.csv'), index=False)
