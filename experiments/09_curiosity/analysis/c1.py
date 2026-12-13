"""Step C1 analysis: effect of the curiosity reward on Model H.
Usage: python c1.py <results folder>   ->  c1_summary.csv, c1_blocks.csv"""
import sys, os
import numpy as np, pandas as pd

R = sys.argv[1] if len(sys.argv) > 1 else "results"
VARIANTS = ["H", "H_c6", "H_c12", "H_c18"]
OPPS = ["Cautious", "Default", "Aggressive", "Reckless"]

def pg(d, f):
    v = d.groupby("game").apply(f)
    return v.mean(), v.std(ddof=1) / np.sqrt(len(v))

rows, blocks = [], []
for v in VARIANTS:
    for o in OPPS:
        d = pd.read_csv(os.path.join(R, f"{v}vs{o}.csv"))
        d["block"] = (d.hand - 1) // 10 + 1
        d["stay_win"] = ((d.otot > 21) | (d.mstart > d.otot)).astype(int)
        d["vs_stay"] = (d.outcome == "win").astype(int) - d.stay_win
        late = d[d.hand > 200]
        cur = d.groupby("game").curious.sum()
        vs, vs_se = pg(late, lambda g: g.vs_stay.mean())
        rows.append(dict(
            variant=v, opponent=o,
            curiosity_rewards_per_game=round(cur.mean(), 2),
            share_in_hands_1_150=round(d[d.hand <= 150].curious.sum() / max(d.curious.sum(), 1), 3),
            rules_end=round(d[d.hand == d.hand.max()].n_new.mean(), 2),
            u_start_1_100=round(d[d.hand <= 100].u_start.mean(), 2),
            u_start_201_300=round(late.u_start.mean(), 2),
            habit_91_100=round(d[d.hand.between(91, 100)].habit.mean(), 3),
            habit_191_200=round(d[d.hand.between(191, 200)].habit.mean(), 3),
            habit_291_300=round(d[d.hand.between(291, 300)].habit.mean(), 3),
            hit_12_16_late=round(late[late.mstart.between(12, 16)].action.eq("h").mean(), 3),
            hit_20_late=round(late[late.mstart == 20].action.eq("h").mean(), 3),
            vs_stay_late=round(vs, 4), se_vs_stay=round(vs_se, 4)))
        b = d.groupby("block").agg(habit=("habit", "mean"), curious=("curious", "mean"),
                                   u_start=("u_start", "mean")).reset_index()
        b.insert(0, "opponent", o); b.insert(0, "variant", v); blocks.append(b)

S = pd.DataFrame(rows)
S.to_csv(os.path.join(R, "c1_summary.csv"), index=False)
pd.concat(blocks).round(4).to_csv(os.path.join(R, "c1_blocks.csv"), index=False)
pd.set_option("display.width", 250)
print(S.to_string(index=False))
