"""Phase 3 analysis: re-adaptation after an opponent switch at hand 201.
Usage: python phase3.py <results folder>
Reads <Model>vs<Schedule>.csv, writes phase3_summary.csv and phase3_blocks.csv."""
import sys, os
import numpy as np, pandas as pd

R = sys.argv[1] if len(sys.argv) > 1 else "results"
MODELS = ["H_nc", "H", "H_alpha0.5"]
SWITCH = {"CautiousToReckless": "Reckless", "RecklessToCautious": "Cautious"}   # schedule -> control
MID = lambda d: d.mstart.between(12, 16)

def load(m, tag):
    d = pd.read_csv(os.path.join(R, f"{m}vs{tag}.csv"))
    d["block"] = (d.hand - 1) // 20 + 1                       # 20 blocks of 20 hands
    d["stay_win"] = ((d.otot > 21) | (d.mstart > d.otot)).astype(int)
    d["win"] = (d.outcome == "win").astype(int)
    d["vs_stay"] = d.win - d.stay_win
    return d

def pg_mean(d, col):
    g = d.groupby("game")[col].mean()
    return g.mean(), g.std(ddof=1) / np.sqrt(len(g))

rows, blocks = [], []
for m in MODELS:
    for sched, ctrl in SWITCH.items():
        s, c = load(m, sched), load(m, ctrl)
        pre = s[(s.hand.between(181, 200)) & MID(s)].action.eq("h").mean()
        hit_s = s[MID(s)].assign(h=lambda x: x.action.eq("h")).groupby("block").h.mean()
        hit_c = c[MID(c)].assign(h=lambda x: x.action.eq("h")).groupby("block").h.mean()
        miss = (hit_s - hit_c) / (pre - hit_c)
        post = range(11, 21)
        # habits
        old = s[(s.hand > 200) & (s.old_habit == 1)]
        # pre-switch hit rate (hands 181-200) of the rules that are "old habits" in that game
        oldrules = set(zip(old.game, old.decider))
        pre_old = s[s.hand.between(181, 200) & MID(s)]
        pre_old = pre_old[[(g, dd) in oldrules for g, dd in zip(pre_old.game, pre_old.decider)]]
        late_old = s[(s.hand > 300) & (s.old_habit == 1) & MID(s)]
        vs_s, se_s = pg_mean(s[s.hand > 200], "vs_stay")
        vs_c, se_c = pg_mean(c[c.hand > 200], "vs_stay")
        row = dict(model=m, schedule=sched,
                   pre_hit_12_16=round(pre, 3),
                   control_hit_12_16_post=round(c[(c.hand > 200) & MID(c)].action.eq("h").mean(), 3),
                   switched_hit_12_16_post=round(s[(s.hand > 200) & MID(s)].action.eq("h").mean(), 3),
                   still_missing_201_300=round(miss.loc[11:15].mean(), 3),
                   still_missing_301_400=round(miss.loc[16:20].mean(), 3),
                   habit_181_200=round(s[s.hand.between(181, 200)].habit.mean(), 3),
                   habit_201_220=round(s[s.hand.between(201, 220)].habit.mean(), 3),
                   habit_381_400=round(s[s.hand.between(381, 400)].habit.mean(), 3),
                   control_habit_381_400=round(c[c.hand.between(381, 400)].habit.mean(), 3),
                   old_habit_201_220=round(s[s.hand.between(201, 220)].old_habit.mean(), 3),
                   old_habit_381_400=round(s[s.hand.between(381, 400)].old_habit.mean(), 3),
                   old_rules_hit_12_16_pre=round(pre_old.action.eq("h").mean(), 3) if len(pre_old) else np.nan,
                   old_rules_hit_12_16_301_400=round(late_old.action.eq("h").mean(), 3) if len(late_old) else np.nan,
                   u_start_200=round(s[s.hand == 200].u_start.mean(), 2),
                   u_start_220=round(s[s.hand == 220].u_start.mean(), 2),
                   u_start_400=round(s[s.hand == 400].u_start.mean(), 2),
                   vs_stay_switched=round(vs_s, 4), vs_stay_control=round(vs_c, 4),
                   cost=round(vs_s - vs_c, 4), se_cost=round(np.hypot(se_s, se_c), 4))
        rows.append(row)
        b = pd.DataFrame({"model": m, "schedule": sched, "block": hit_s.index,
                          "hit_switched": hit_s.values, "hit_control": hit_c.reindex(hit_s.index).values,
                          "still_missing": miss.reindex(hit_s.index).values,
                          "habit_switched": s.groupby("block").habit.mean().values,
                          "old_habit": s.groupby("block").old_habit.mean().values,
                          "u_start": s.groupby("block").u_start.mean().values})
        blocks.append(b)

S = pd.DataFrame(rows)
S.to_csv(os.path.join(R, "phase3_summary.csv"), index=False)
pd.concat(blocks).round(4).to_csv(os.path.join(R, "phase3_blocks.csv"), index=False)
pd.set_option("display.width", 250)
print(S.T.to_string())
