"""Step 3: round robin of B, C, D, U, U0 (model vs model).

Win matrix: row = the model, column = its opponent, value = the row model's win rate.
Self-play cells average both seats (each seat is also checked separately).
Usage (one or more data folders, pooled): python step3.py <data folder> [<data folder> ...]
"""
import sys, os
import numpy as np, pandas as pd

MODELS = ['B', 'C', 'D', 'U', 'U0']
# Step 1, against the default rule (1,000 games): win rate, hits per game
STEP1 = {'B': (0.323, 91.0), 'C': (0.381, 57.6), 'D': (0.365, 46.3), 'U': (0.363, 69.4), 'U0': (0.369, 68.7)}


def load_pair(a, b):
    parts = []
    for i, folder in enumerate(sys.argv[1:]):
        f = os.path.join(folder, f'{a}vs{b}.csv')
        if os.path.exists(f):
            x = pd.read_csv(f, keep_default_na=False)
            x['game'] += 10000 * i
            parts.append(x)
    return pd.concat(parts, ignore_index=True) if parts else None


def side(d, s):
    g = d.groupby('game')
    w = g[f'{s}_outcome'].apply(lambda x: (x == 'win').mean())
    return dict(win=w.mean(), se=w.std() / np.sqrt(len(w)),
                hits=g[f'{s}_action'].apply(lambda x: (x == 'h').sum()).mean(),
                busts=g[f'{s}_result'].apply(lambda x: (x == 'bust').sum()).mean(),
                ties=g[f'{s}_outcome'].apply(lambda x: (x == 'tie').sum()).mean(),
                both_bust=g[f'{s}_outcome'].apply(lambda x: (x == 'both_bust').sum()).mean(),
                wins_per_game=w)


def wsls(d, s):
    """P(same bust choice as at this side's previous bust)."""
    same, n = 0, 0
    for _, g in d.groupby('game'):
        les = g[f'{s}_lesson']
        b = les[les.str.startswith('results-bust-')].values
        same += (b[1:] == b[:-1]).sum(); n += max(len(b) - 1, 0)
    return same / n if n else np.nan


rows = []
for i, a in enumerate(MODELS):
    for b in MODELS[i:]:
        d = load_pair(a, b)
        if d is None:
            continue
        s1, s2 = side(d, 'p1'), side(d, 'p2')
        rep = dict(games=d.game.nunique(), ties=s1['ties'], both_bust=s1['both_bust'])
        if a == b:   # self-play: one cell, both seats averaged; keep the seat check
            z = (s1['win'] - s2['win']) / np.sqrt(s1['se'] ** 2 + s2['se'] ** 2)
            w = pd.concat([s1['wins_per_game'], s2['wins_per_game']])
            rows.append(dict(model=a, opponent=b, win=w.mean(), se=w.std() / np.sqrt(len(w)),
                             hits=(s1['hits'] + s2['hits']) / 2, busts=(s1['busts'] + s2['busts']) / 2,
                             seat_z=z, repeat=np.nanmean([wsls(d, 'p1'), wsls(d, 'p2')]) if a in ('U', 'U0') else np.nan, **rep))
        else:
            for m, o, s in [(a, b, s1), (b, a, s2)]:
                seat = 'p1' if m == a else 'p2'
                rows.append(dict(model=m, opponent=o, win=s['win'], se=s['se'], hits=s['hits'], busts=s['busts'],
                                 seat_z=np.nan, repeat=wsls(d, seat) if m in ('U', 'U0') else np.nan, **rep))

t = pd.DataFrame(rows)
t['win_vs_default_rule'] = t.model.map(lambda m: STEP1[m][0])
t['hits_vs_default_rule'] = t.model.map(lambda m: STEP1[m][1])
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 30)
print(t.drop(columns=['win_vs_default_rule', 'hits_vs_default_rule']).round(3).to_string(index=False))
t.to_csv(os.path.join(sys.argv[1], 'step3_long.csv'), index=False)

print('\nWin matrix (row model vs column opponent):')
wm = t.pivot(index='model', columns='opponent', values='win').loc[MODELS, MODELS]
print(wm.round(3).to_string()); wm.to_csv(os.path.join(sys.argv[1], 'step3_win_matrix.csv'))
print('\nHits per game matrix:')
print(t.pivot(index='model', columns='opponent', values='hits').loc[MODELS, MODELS].round(1).to_string())
print('\nStep 1 (vs default rule) for reference:', STEP1)

print('\nP2: against B vs against the default rule; C minus D against B')
for m in MODELS[1:]:
    r = t[(t.model == m) & (t.opponent == 'B')].iloc[0]
    print(f'  {m}: vs B {r.win:.3f}  vs default rule {STEP1[m][0]:.3f}')
c = t[(t.model == 'C') & (t.opponent == 'B')].iloc[0]; dd = t[(t.model == 'D') & (t.opponent == 'B')].iloc[0]
print(f'  C - D vs B: {(c.win - dd.win) * 100:+.2f} pts, se {np.sqrt(c.se ** 2 + dd.se ** 2) * 100:.2f}')

print('\nP3: best and worst model against each opponent')
for o in MODELS:
    col = t[t.opponent == o].set_index('model').win
    print(f'  vs {o}: best {col.idxmax()} ({col.max():.3f}), worst {col.idxmin()} ({col.min():.3f}); order {list(col.sort_values(ascending=False).index)}')
