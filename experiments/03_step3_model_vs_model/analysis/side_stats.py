"""Per-side summary of a model-vs-model CSV (one row per hand, p1_ and p2_ columns).
Usage: python side_stats.py file.csv [file.csv ...]   (files are pooled; games renumbered)"""
import sys
import numpy as np, pandas as pd

def load(files):
    parts = []
    for i, f in enumerate(files):
        x = pd.read_csv(f, keep_default_na=False); x['game'] += 10000 * i; parts.append(x)
    return pd.concat(parts, ignore_index=True)

def side(d, s):
    g = d.groupby('game')
    wins = g[f'{s}_outcome'].apply(lambda x: (x == 'win').mean())
    return dict(player=d[s].iloc[0], seat=s, win=wins.mean(), se=wins.std() / np.sqrt(len(wins)),
                hits=g[f'{s}_action'].apply(lambda x: (x == 'h').sum()).mean(),
                busts=g[f'{s}_result'].apply(lambda x: (x == 'bust').sum()).mean(),
                ties=g[f'{s}_outcome'].apply(lambda x: (x == 'tie').sum()).mean(),
                both_bust=g[f'{s}_outcome'].apply(lambda x: (x == 'both_bust').sum()).mean(),
                fails=g[f'{s}_failed'].sum().mean())

if __name__ == '__main__':
    d = load(sys.argv[1:])
    print(f"{sys.argv[1]}: {d.game.nunique()} games")
    print(pd.DataFrame([side(d, 'p1'), side(d, 'p2')]).round(4).to_string(index=False))
