"""Phase 4 analysis: does frustration help re-adaptation after an opponent switch?
Usage: python phase4.py <results folder>
Writes phase4_summary.csv (one row per model x schedule) and phase4_blocks.csv."""
import sys, os
import numpy as np, pandas as pd

R = sys.argv[1] if len(sys.argv) > 1 else "results"
MODELS = ["H", "H_egs", "H_ans", "H_alpha"]
SWITCH = {"CautiousToReckless": ("Reckless", -1), "RecklessToCautious": ("Cautious", +1)}
# sign: +1 means adapting = hitting MORE (new opponent cautious), -1 = hitting less

def load(m, tag):
    d = pd.read_csv(os.path.join(R, f"{m}vs{tag}.csv"))
    d["block"] = (d.hand - 1) // 20 + 1
    d["stay_win"] = ((d.otot > 21) | (d.mstart > d.otot)).astype(int)
    d["vs_stay"] = (d.outcome == "win").astype(int) - d.stay_win
    return d

def hit_pg(d, lo, hi):
    x = d[d.hand.between(lo, hi) & d.mstart.between(12, 16)]
    return x.groupby("game").action.apply(lambda s: (s == "h").mean())

def mse(v):
    v = v.dropna(); return v.mean(), v.std(ddof=1) / np.sqrt(len(v))

rows, blocks, adapt = [], [], {}
for m in MODELS:
    for sched, (ctrl, sign) in SWITCH.items():
        s, c = load(m, sched), load(m, ctrl)
        a, a_se = mse((hit_pg(s, 301, 400) - hit_pg(s, 101, 200)) * sign)
        adapt[m, sched] = (a, a_se)
        vs_s, se_s = mse(s[s.hand > 200].groupby("game").vs_stay.mean())
        vs_c, se_c = mse(c[c.hand > 200].groupby("game").vs_stay.mean())
        rows.append(dict(model=m, schedule=sched, adaptation=round(a, 4), se_adaptation=round(a_se, 4),
                         frustration_181_200=round(s[s.hand.between(181, 200)].frustration.mean(), 3),
                         frustration_201_250=round(s[s.hand.between(201, 250)].frustration.mean(), 3),
                         frustration_351_400=round(s[s.hand.between(351, 400)].frustration.mean(), 3),
                         habit_181_200=round(s[s.hand.between(181, 200)].habit.mean(), 3),
                         habit_381_400=round(s[s.hand.between(381, 400)].habit.mean(), 3),
                         vs_stay_switched_201_400=round(vs_s, 4), se_switched=round(se_s, 4),
                         vs_stay_control_201_400=round(vs_c, 4), se_control=round(se_c, 4)))
        blocks.append(pd.DataFrame({"model": m, "schedule": sched,
                                    "block": sorted(s.block.unique()),
                                    "frustration": s.groupby("block").frustration.mean().values,
                                    "habit": s.groupby("block").habit.mean().values,
                                    "hit_12_16": s[s.mstart.between(12, 16)].groupby("block").action.apply(lambda x: (x == "h").mean()).values}))
S = pd.DataFrame(rows)
for sched in SWITCH:
    for m in MODELS[1:]:
        d = adapt[m, sched][0] - adapt["H", sched][0]
        se = np.hypot(adapt[m, sched][1], adapt["H", sched][1])
        S.loc[(S.model == m) & (S.schedule == sched), "adapt_minus_H"] = round(d, 4)
        S.loc[(S.model == m) & (S.schedule == sched), "z_vs_H"] = round(d / se, 2)
S.to_csv(os.path.join(R, "phase4_summary.csv"), index=False)
pd.concat(blocks).round(4).to_csv(os.path.join(R, "phase4_blocks.csv"), index=False)
pd.set_option("display.width", 250)
print(S.T.to_string())
