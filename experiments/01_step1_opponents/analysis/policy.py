"""How close is each model's play to optimal play for its opponent?
agree   = share of hands where the model's action equals the optimal action
late    = win rate in hands 76-100
Usage (one or more data folders, pooled): python policy.py <data folder> [<data folder> ...]
"""
import sys, os
from itertools import product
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


P = {c: (4/13 if c == 10 else 1/13) for c in range(1, 11)}
def score(cs):
    t = sum(cs)
    for _ in range(cs.count(1)):
        if t + 10 <= 21: t += 10
    return t
RULES = {'cautious': lambda s: s < 13, 'default': lambda s: s < 15,
         'aggressive': lambda s: s < 17, 'reckless': lambda s: True}
def opp_dist(oc1, rule):
    d = {}
    for oc2 in P:
        two = [oc1, oc2]
        if rule(score(two)):
            for oc3 in P:
                s = score(two + [oc3]); d[s] = d.get(s, 0) + P[oc2] * P[oc3]
        else:
            s = score(two); d[s] = d.get(s, 0) + P[oc2]
    return d
def pwin(m, od): return 0 if m > 21 else sum(p for o, p in od.items() if o > 21 or m > o)
def optimal(rule):
    pol = {}
    for a, b, oc1 in product(P, P, P):
        od = opp_dist(oc1, rule)
        ps = pwin(score([a, b]), od); ph = sum(P[c] * pwin(score([a, b, c]), od) for c in P)
        pol[(a, b, oc1)] = 'h' if ph > ps else 's'
    return pol

rows = []
for o, rule in RULES.items():
    pol = optimal(rule)
    for m in ['B', 'C', 'D', 'U', 'U0']:
        d = load(m, o)
        if d is None:
            continue
        oc1 = np.where(d.ostart == 11, 1, d.ostart)
        best = np.array([pol[(a, b, c)] for a, b, c in zip(d.mc1, d.mc2, oc1)])
        late = d[d.hand > 75]
        rows.append(dict(opponent=o, model=m, agree=(d.action.values == best).mean(),
                         agree_stay=(best == 's').mean(), late_win=(late.outcome == 'win').mean(),
                         hit_when_opt_stay=((d.action.values == 'h') & (best == 's')).mean(),
                         stay_when_opt_hit=((d.action.values == 's') & (best == 'h')).mean()))
t = pd.DataFrame(rows)
print(t.round(3).to_string(index=False))
t.to_csv(os.path.join(sys.argv[1], 'policy_summary.csv'), index=False)
