"""Was each stored lesson right? For every hand, work out what hitting and what staying
would have given (same cards, same opponent hand), then compare with the action stored.
  right   = the stored action wins, the other loses
  wrong   = the stored action loses, the other wins
  neutral = both win or both lose (the lesson carries no real information)
Usage (one or more data folders, pooled): python lessons.py <data folder> [<data folder> ...]
"""
import sys, os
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


def score(cards):
    t = sum(cards)
    for _ in range(cards.count(1)):
        if t + 10 <= 21: t += 10
    return t

def wins(m, o):          # same rule as compute-outcome; a tie is a loss
    return m <= 21 and (o > 21 or m > o)

STORED = {'results-should-hit-win': 'h', 'results-should-hit-stay-win': 's',
          'results-stay-lose': 'h', 'results-hit-bust': 's', 'results-hit-lose': 's',
          'results-bust-cautious': 's', 'results-bust-persist': 'h'}

rows = []
for m in ['B', 'C', 'D', 'U', 'U0']:
    for o in ['cautious', 'default', 'aggressive', 'reckless']:
        d = load(m, o)
        if d is None:
            continue
        stay_t = [score([a, b]) for a, b in zip(d.mc1, d.mc2)]
        hit_t = [score([a, b, c]) for a, b, c in zip(d.mc1, d.mc2, d.card3)]
        d['win_stay'] = [wins(s, t) for s, t in zip(stay_t, d.otot)]
        d['win_hit'] = [wins(h, t) for h, t in zip(hit_t, d.otot)]
        # check: the counterfactual for the action actually taken must equal the real outcome
        actual = np.where(d.action == 'h', d.win_hit, d.win_stay)
        mism = int((actual != (d.outcome == 'win')).sum())
        L = d[d.lesson != ''].copy()
        L['stored'] = L.lesson.map(STORED)
        ws = np.where(L.stored == 'h', L.win_hit, L.win_stay)
        wo = np.where(L.stored == 'h', L.win_stay, L.win_hit)
        L['verdict'] = np.where(ws & ~wo, 'right', np.where(~ws & wo, 'wrong', 'neutral'))
        for les, g in L.groupby('lesson'):
            v = g.verdict.value_counts(normalize=True)
            rows.append(dict(model=m, opponent=o, lesson=les, stored=STORED[les], per_game=len(g) / d.game.nunique(),
                             right=v.get('right', 0), wrong=v.get('wrong', 0), neutral=v.get('neutral', 0)))
        v = L.verdict.value_counts()
        rows.append(dict(model=m, opponent=o, lesson='ALL', stored='', per_game=len(L) / d.game.nunique(),
                         right=v.get('right', 0) / len(L), wrong=v.get('wrong', 0) / len(L),
                         neutral=v.get('neutral', 0) / len(L), mismatches=mism))
t = pd.DataFrame(rows)
pd.set_option('display.width', 200); pd.set_option('display.max_rows', 200)
print(t.round(3).to_string(index=False))
t.to_csv(os.path.join(sys.argv[1], 'lessons_summary.csv'), index=False)
