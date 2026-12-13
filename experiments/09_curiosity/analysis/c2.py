"""Step C2 analysis: how long Model HC keeps playing, by curiosity strength and opponent.
Usage: python c2.py <results folder>  -> c2_summary.csv, c2_hazard.csv
Hands played = (last hand - 1) if the game ended by quitting, else 300 (time limit).
Game length is capped at 300, so its mean is a restricted mean (standard for capped data)."""
import sys, os
import numpy as np, pandas as pd

R = sys.argv[1] if len(sys.argv) > 1 else "results"
VARIANTS = ["HC", "HC_c6", "HC_c12", "HC_c18"]
OPPS = ["Cautious", "Default", "Aggressive", "Reckless"]
BINS = [(1, 50), (51, 100), (101, 150), (151, 200), (201, 250), (251, 300)]

rows, haz = [], []
for v in VARIANTS:
    for o in OPPS:
        d = pd.read_csv(os.path.join(R, f"{v}vsO.csv".replace("O", o)))
        g = d.groupby("game")
        played = g.apply(lambda x: x.hand.max() - 1 if x.quit.max() == 1 else x.hand.max())
        n = len(played)
        play = d[d.quit == 0]
        rows.append(dict(
            variant=v, opponent=o, games=n,
            mean_hands=round(played.mean(), 1), se_mean=round(played.std(ddof=1) / np.sqrt(n), 1),
            median_hands=float(played.median()),
            quit_before_50=round((played < 50).mean(), 3),
            reached_300=round((played == 300).mean(), 3),
            curiosity_per_game=round(g.curious.sum().mean(), 2),
            curiosity_per_100_hands=round(100 * d.curious.sum() / len(play), 2),
            u_continue_1_50=round(play[play.hand <= 50].u_continue.mean(), 2),
            u_continue_151_300=round(play[play.hand > 150].u_continue.mean(), 2) if (play.hand > 150).any() else np.nan,
            win_rate=round((play.outcome == "win").mean(), 3)))
        for lo, hi in BINS:
            alive = (played >= lo - 1).sum() - 0      # games that reached the start of this bin
            quits = ((played >= lo - 1) & (played <= hi - 1) & (played < 300)).sum()
            haz.append(dict(variant=v, opponent=o, bin=f"{lo}-{hi}", alive=int(alive), quits=int(quits),
                            hazard_per_50=round(quits / alive, 3) if alive else np.nan))
S = pd.DataFrame(rows)
S.to_csv(os.path.join(R, "c2_summary.csv"), index=False)
pd.DataFrame(haz).to_csv(os.path.join(R, "c2_hazard.csv"), index=False)
pd.set_option("display.width", 250)
print(S.to_string(index=False))
