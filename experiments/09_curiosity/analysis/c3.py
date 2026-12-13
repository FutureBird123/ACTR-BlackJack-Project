"""Step C3 analysis. Usage: python c3.py <results folder>  -> c3_partA.csv, c3_partB1.csv, c3_partB2.csv"""
import sys, os
import numpy as np, pandas as pd

R = sys.argv[1] if len(sys.argv) > 1 else "results"
rd = lambda f: pd.read_csv(os.path.join(R, f))
pd.set_option("display.width", 250)

def played(d):
    return d.groupby("game").apply(lambda x: x.hand.max() - 1 if x.quit.max() == 1 else x.hand.max())

def vs_stay(d):
    stay = ((d.otot > 21) | (d.mstart > d.otot)).astype(int)
    return ((d.outcome == "win").astype(int) - stay).mean()

# ---------------- Part A: levels of thinking
A = []
for model, variants in [("HC_nc", ["HC_nc_c18"]), ("HC", ["HC", "HC_c12", "HC_c18"]), ("H2C", ["H2C", "H2C_c12", "H2C_c18"])]:
    for v in variants:
        for o in ["Default", "Cautious"]:
            d = rd(f"{v}vs{o}.csv"); p = played(d); play = d[d.quit == 0]
            early, mid = play[play.hand <= 100], play[play.hand.between(101, 200)]
            A.append(dict(level=model, variant=v, opponent=o,
                          mean_hands=round(p.mean(), 1), se=round(p.std(ddof=1) / np.sqrt(len(p)), 1),
                          quit_before_50=round((p < 50).mean(), 3), reached_300=round((p == 300).mean(), 3),
                          new_rules_per_100_hands_1_100=round(100 * early.groupby("game").n_new.max().sum() / len(early), 2) if len(early) else np.nan,
                          new_rules_per_100_hands_101_200=round(100 * (mid.groupby("game").n_new.max() - mid.groupby("game").n_new.min()).sum() / len(mid), 2) if len(mid) else np.nan,
                          curiosity_per_100_hands=round(100 * d.curious.sum() / len(play), 2),
                          win_rate=round((play.outcome == "win").mean(), 3), vs_stay=round(vs_stay(play), 4),
                          habit=round(play.habit.mean(), 3)))
A = pd.DataFrame(A); A.to_csv(os.path.join(R, "c3_partA.csv"), index=False)
print("PART A\n", A.to_string(index=False))

# ---------------- Part B1: switch without quitting
B1 = []
for v, tag in [("H", "B1_Hvs"), ("H_c18", "B1_H_c18vs")]:
    for sched, sign in [("CautiousToReckless", -1), ("RecklessToCautious", 1)]:
        d = rd(f"{tag}{sched}.csv")
        g = d.groupby("game")
        nn = d.pivot(index="game", columns="hand", values="n_new")      # every game has all 400 hands
        newrules = {f"{lo}-{lo+49}": round((nn[lo + 49] - (nn[lo - 1] if lo > 1 else 0)).mean(), 2)
                    for lo in (1, 51, 101, 151, 201, 251, 301, 351)}
        x = d[d.mstart.between(12, 16)]
        before = x[x.hand.between(101, 200)].groupby("game").action.apply(lambda s: (s == "h").mean())
        after = x[x.hand.between(301, 400)].groupby("game").action.apply(lambda s: (s == "h").mean())
        ad = ((after - before) * sign).dropna()
        row = dict(variant=v, schedule=sched, adaptation=round(ad.mean(), 4), se=round(ad.std() / np.sqrt(len(ad)), 4),
                   curiosity_per_game=round(g.curious.sum().mean(), 2))
        row.update({f"new_rules_{k}": val for k, val in newrules.items()})
        B1.append(row)
B1 = pd.DataFrame(B1); B1.to_csv(os.path.join(R, "c3_partB1.csv"), index=False)
print("\nPART B1\n", B1.T.to_string())

# ---------------- Part B2: switch with quitting (reckless > cautious)
B2 = []
for v in ["HC", "HC_c18"]:
    d = rd(f"B2_{v}vsRecklessToCautious.csv"); p = played(d)
    alive200 = p[p >= 200]
    q = lambda lo, hi, base: ((base >= lo - 1) & (base <= hi - 1) & (base < 400)).sum()
    B2.append(dict(variant=v, games=len(p), alive_at_200=len(alive200),
                   quit_151_200_share_of_alive_150=round(q(151, 200, p[p >= 150]) / (p >= 150).sum(), 3),
                   quit_201_250_share_of_alive_200=round(q(201, 250, alive200) / len(alive200), 3),
                   quit_201_300_share_of_alive_200=round(q(201, 300, alive200) / len(alive200), 3),
                   reached_400=round((p == 400).mean(), 3), mean_hands=round(p.mean(), 1),
                   curiosity_201_250_per_game_alive=round(d[d.hand.between(201, 250) & d.game.isin(alive200.index)].curious.sum() / len(alive200), 2),
                   curiosity_151_200_per_game_alive=round(d[d.hand.between(151, 200) & d.game.isin(alive200.index)].curious.sum() / len(alive200), 2)))
B2 = pd.DataFrame(B2); B2.to_csv(os.path.join(R, "c3_partB2.csv"), index=False)
print("\nPART B2\n", B2.T.to_string())
