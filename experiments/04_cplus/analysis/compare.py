"""C+ vs C, per opponent: win rate, difference with SE, hits, agreement with best play,
and how many hit+win hands produce a stored lesson.
Usage: python compare.py <step1 folder> <cplus folder>"""
import sys, os
from itertools import product
import numpy as np, pandas as pd

S1, CP = sys.argv[1], sys.argv[2]
OPP = ['cautious', 'default', 'aggressive', 'reckless']
REF = {'cautious': (0.340, 0.495), 'default': (0.336, 0.458), 'aggressive': (0.369, 0.452), 'reckless': (0.559, 0.623)}
RULES = {'cautious': lambda s: s < 13, 'default': lambda s: s < 15, 'aggressive': lambda s: s < 17, 'reckless': lambda s: True}
P = {c: (4/13 if c == 10 else 1/13) for c in range(1, 11)}

def score(cs):
    t = sum(cs)
    for _ in range(cs.count(1)):
        if t + 10 <= 21: t += 10
    return t

def best_policy(rule):
    pol = {}
    for a, b, oc1 in product(P, P, P):
        od = {}
        for oc2 in P:
            two = [oc1, oc2]
            if rule(score(two)):
                for oc3 in P: s = score(two + [oc3]); od[s] = od.get(s, 0) + P[oc2] * P[oc3]
            else:
                s = score(two); od[s] = od.get(s, 0) + P[oc2]
        pw = lambda m: 0 if m > 21 else sum(p for o, p in od.items() if o > 21 or m > o)
        pol[(a, b, oc1)] = 'h' if sum(P[c] * pw(score([a, b, c])) for c in P) > pw(score([a, b])) else 's'
    return pol

def load(folder, name):
    parts = []
    for i, sub in enumerate(['data', 'data_rep2']):
        x = pd.read_csv(os.path.join(folder, sub, name), keep_default_na=False); x['game'] += 10000 * i; parts.append(x)
    return pd.concat(parts, ignore_index=True)

rows = []
for o in OPP:
    pol = best_policy(RULES[o])
    for label, d in [('C', load(S1, f'Cvs{o.capitalize()}.csv')), ('C+', load(CP, f'Cplusvs{o.capitalize()}.csv'))]:
        w = d.groupby('game').outcome.apply(lambda s: (s == 'win').mean())
        oc1 = np.where(d.ostart == 11, 1, d.ostart)
        best = np.array([pol[k] for k in zip(d.mc1, d.mc2, oc1)])
        hw = d[(d.action == 'h') & (d.outcome == 'win')]
        stay, top = REF[o]
        rows.append(dict(opponent=o, model=label, win=w.mean(), se=w.std() / np.sqrt(len(w)), w=w,
                         position=(w.mean() - stay) / (top - stay),
                         late=(d[d.hand > 75].outcome == 'win').mean(),
                         hits=(d.action == 'h').sum() / d.game.nunique(),
                         busts=(d.mresult == 'bust').sum() / d.game.nunique(),
                         agree=(d.action.values == best).mean(),
                         hit_when_best_stay=((d.action.values == 'h') & (best == 's')).mean(),
                         hitwin_lessons=(hw.lesson == 'results-should-hit-win').sum() / d.game.nunique(),
                         lessons=(d.lesson != '').sum() / d.game.nunique()))
t = pd.DataFrame(rows)
out = []
for o in OPP:
    c, p = t[(t.opponent == o) & (t.model == 'C')].iloc[0], t[(t.opponent == o) & (t.model == 'C+')].iloc[0]
    diff = p.win - c.win; se = np.sqrt(p.se ** 2 + c.se ** 2)
    out.append(dict(opponent=o, always_stay=REF[o][0], C=c.win, Cplus=p.win, gain_pts=diff * 100, z=diff / se,
                    Cplus_vs_stay_z=(p.win - REF[o][0]) / p.se, pos_C=c.position, pos_Cplus=p.position,
                    late_C=c.late, late_Cplus=p.late, hits_C=c.hits, hits_Cplus=p.hits,
                    agree_C=c.agree, agree_Cplus=p.agree, hitwin_lessons_C=c.hitwin_lessons, hitwin_lessons_Cplus=p.hitwin_lessons,
                    busts_C=c.busts, busts_Cplus=p.busts))
r = pd.DataFrame(out)
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 30)
print(r.round(3).T.to_string())
r.to_csv(os.path.join(CP, 'results', 'cplus_vs_c.csv'), index=False)
