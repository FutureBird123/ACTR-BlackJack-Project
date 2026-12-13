"""Step 2 extras: average post-switch gaps with SEs (game = unit), share of the needed
change still missing, and U vs U0.  Usage: python step2_extra.py <folder> [<folder> ...]"""
import sys, os
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from step2 import load, SWITCH  # noqa: E402  (step2 prints its tables when imported)

def per_game(d, lo, hi, col):
    x = d[(d.hand >= lo) & (d.hand <= hi)]
    return x.groupby('game')[col].mean()

def diff(a, b):
    return a.mean() - b.mean(), np.sqrt(a.var() / len(a) + b.var() / len(b))

rows = []
for m in ['C', 'D', 'U', 'U0']:
    for sched, ctrl in SWITCH.items():
        sw, ct = load(m, sched), load(m, ctrl)
        old = load(m, 'DefaultOnly' if sched.startswith('Default') else 'RecklessOnly')
        need = per_game(old, 101, 200, 'hit').mean() - per_game(ct, 101, 200, 'hit').mean()  # change a full adapter makes
        r = dict(model=m, schedule=sched, needed_change=need)
        for lo, hi, tag in [(101, 110, 'first10'), (101, 200, 'all100'), (191, 200, 'last10')]:
            g, se = diff(per_game(sw, lo, hi, 'hit'), per_game(ct, lo, hi, 'hit'))
            r[f'hit_gap_{tag}'] = g; r[f'se_{tag}'] = se
        r['missing_first10'] = r['hit_gap_first10'] / need
        r['missing_last10'] = r['hit_gap_last10'] / need
        g, se = diff(per_game(sw, 101, 200, 'win'), per_game(ct, 101, 200, 'win'))
        r['win_gap_all100'] = g; r['win_z'] = g / se
        g, se = diff(per_game(sw, 101, 200, 'win'), per_game(ct, 1, 100, 'win'))
        r['win_vs_fresh'] = g; r['win_vs_fresh_z'] = g / se
        rows.append(r)
t = pd.DataFrame(rows)
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 30)
print(t.round(3).to_string(index=False))
t.to_csv(os.path.join(sys.argv[1], 'step2_extra.csv'), index=False)

print('\nU minus U0, average hit gap over hands 101-200 (positive = U further from the control):')
for sched, ctrl in SWITCH.items():
    gu = per_game(load('U', sched), 101, 200, 'hit') - per_game(load('U', ctrl), 101, 200, 'hit').mean()
    g0 = per_game(load('U0', sched), 101, 200, 'hit') - per_game(load('U0', ctrl), 101, 200, 'hit').mean()
    sign = 1 if sched == 'DefaultToReckless' else -1
    d, se = diff(sign * gu, sign * g0)
    print(f'  {sched}: {d*100:+.2f} pts, se {se*100:.2f} (approx.; ignores control SE), z {d/se:+.1f}')
