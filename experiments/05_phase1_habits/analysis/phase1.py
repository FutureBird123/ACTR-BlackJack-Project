"""Phase 1 analysis: win rates, habit share, hit rate by total, which habits form.
Usage: python phase1.py <results folder>      (reads <Model>vs<Opponent>.csv files)
Writes phase1_summary.csv, phase1_blocks.csv, phase1_bytotal.csv into the same folder."""
import sys, glob, os
import numpy as np, pandas as pd

R = sys.argv[1] if len(sys.argv) > 1 else "results"
MODELS, OPPS = ["H", "H_nc", "C"], ["Cautious", "Default", "Aggressive", "Reckless"]

def load(m, o):
    f = os.path.join(R, f"{m}vs{o}.csv")
    return pd.read_csv(f) if os.path.exists(f) else None

def rate(d, col="outcome", val="win"):
    g = d.groupby("game")[col].apply(lambda s: (s == val).mean())
    return g.mean(), g.std(ddof=1) / np.sqrt(len(g))

summ, blocks, bytot = [], [], []
for m in MODELS:
    for o in OPPS:
        d = load(m, o)
        if d is None:
            continue
        d["block"] = (d.hand - 1) // 10 + 1
        row = dict(model=m, opponent=o, games=d.game.nunique(), hands=d.hand.max())
        for name, part in [("all", d), ("early", d[d.hand <= 100]), ("late", d[d.hand > 200])]:
            w, se = rate(part)
            row[f"win_{name}"], row[f"se_{name}"] = round(w, 4), round(se, 4)
        late = d[d.hand > 200]
        row["hit_late"] = round((late.action == "h").mean(), 3)
        row["habit_late"] = round(late.habit.mean(), 3)
        row["habit_last10"] = round(d[d.hand > d.hand.max() - 10].habit.mean(), 3)
        row["rules_end"] = round(d[d.hand == d.hand.max()].n_new.mean(), 1)
        row["near_share"] = round((d.decider == "remember-near").mean(), 3)
        summ.append(row)
        b = d.groupby("block").agg(habit=("habit", "mean"),
                                   win=("outcome", lambda s: (s == "win").mean()),
                                   hit=("action", lambda s: (s == "h").mean())).reset_index()
        b.insert(0, "opponent", o); b.insert(0, "model", m); blocks.append(b)
        t = late.groupby("mstart").agg(n=("hand", "size"),
                                       hit=("action", lambda s: (s == "h").mean()),
                                       habit=("habit", "mean")).reset_index()
        hab = late[late.habit == 1].groupby("mstart").action.apply(lambda s: (s == "s").mean())
        t["habit_stay_share"] = t.mstart.map(hab)
        # mean hand at which each total was first decided by a habit (games where it happened)
        first = d[d.habit == 1].groupby(["game", "mstart"]).hand.min().groupby("mstart")
        t["first_habit_hand"] = t.mstart.map(first.mean())
        t["games_with_habit"] = t.mstart.map(first.size() / d.game.nunique())
        t.insert(0, "opponent", o); t.insert(0, "model", m); bytot.append(t)

S = pd.DataFrame(summ); S.to_csv(os.path.join(R, "phase1_summary.csv"), index=False)
pd.concat(blocks).round(4).to_csv(os.path.join(R, "phase1_blocks.csv"), index=False)
pd.concat(bytot).round(4).to_csv(os.path.join(R, "phase1_bytotal.csv"), index=False)
print(S.to_string(index=False))
