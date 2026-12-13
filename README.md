# Learning, habits, frustration and curiosity in ACT-R: a 1-hit Blackjack study

ACT-R models of learning from outcomes in the 1-hit Blackjack game from the ACT-R tutorial
(Unit 5). The models learn from their own hands, form habits through production compilation
(Unit 7), and are extended with a frustration signal and with Nagashima's curiosity mechanism.

**Author:** Muhammad Hammad Ijaz, with Prof. Junya Morita (Shizuoka University).
**Status:** work in progress; not yet published. Results may change.

## Main findings so far

1. **Learning from outcomes works only when the lesson is valid.** Models differ in which
   hands they learn from (Models A to D). Learning from busts helps; learning from losses
   where the other choice would also have lost does not.
2. **Utility learning gives win-stay, lose-shift without better play.**
3. **Results hold across opponents** (Steps 1 to 3), but no learning model beats simple fixed
   rules, and models adapt slowly when the opponent changes.
4. **Habits (production compilation)** turn memory-based choices into rules such as
   "total 20 -> stay". The habits depend on the opponent and help a little (+1.2 points).
5. **ACT-R habits stay sensitive to outcomes.** After the opponent changes, declarative
   memory is the part that does not adapt; habits are the part that does.
6. **Frustration** (losing more than usual) helps re-adaptation only by raising the average
   utility learning rate; its timing adds nothing.
7. **Curiosity** (Nagashima's mechanism: a reward for each new compiled rule) makes the model
   keep playing much longer, mainly by preventing early quitting, but does not change how
   well it plays. It does not return after the opponent changes.

Every step was replicated on a second machine. Each experiment folder has the predictions
(written before the main runs), the results and the run instructions.

## Requirements

- **ACT-R 7** (tested with ACT-R 7.27.7 on SBCL, and with the ACT-R standalone version
  (Clozure CL) on Windows).
- **The Unit 5 game code `onehit.lisp`**, shipped with ACT-R in `tutorial/lisp/onehit.lisp`.
  It is not included here; load it from your ACT-R installation.
- **Python 3** with `pandas` and `numpy` for the analysis scripts (`matplotlib` for the figures).

## Quick start

In the ACT-R Lisp prompt (use full paths with forward slashes):

```lisp
(load ".../ACT-R/tutorial/lisp/onehit.lisp")   ; the game
(load ".../harness/play-h.lisp")               ; a harness
(load ".../models/habit/ModelH.lisp")          ; a model
(run-games-h "H" "reckless" 50 "HvsReckless.csv" 300)
```

Then analyse the CSV with the matching script in `experiments/.../analysis/`.

- Load one harness per Lisp session (several define the same helper functions).
- Harness functions append to existing CSV files, so use a new file name for each run.
- Random seeds are not fixed: reruns match within the standard errors given in each
  `RESULTS.txt`, not exactly.

## Repository layout

```
models/
  conditions/   Models A-D (A = the original lab file, unchanged; it always stays)
  sweeps/       Model C/D with counting lines, and Model C at other :rt/:ans/:mp values
  utility/      Model C with utility learning between two bust lessons (U) and control (U0)
  cplus/        Model C+ (only learns "hit" from wins that needed the hit)
  habit/        Model H (habits by production compilation) and its controls and variants
  curiosity/    Models HC, HC_nc, H2C (Model H / H2 with Continue/Stop)
harness/        Lisp code that runs the games and writes one CSV row per game or hand
experiments/    One folder per step: predictions, results, run instructions, analysis
figures/        Figures 1-9 and the scripts that draw them
```

### Models

| File | What it is |
| --- | --- |
| `conditions/ModelA.lisp` | The lab file, unchanged. Its feedback productions fail to load, so it always stays. |
| `conditions/ModelB.lisp` | A with the load errors fixed: learns from hit+win, stay+win, stay+lose. |
| `conditions/ModelC.lisp` | B + learns "stay" after a bust. The main memory model. |
| `conditions/ModelD.lisp` | C + learns "stay" after a hit that loses. |
| `utility/ModelC_U*.lisp` | C with two competing bust lessons chosen by utility learning; `U0` = control. |
| `cplus/ModelCplus.lisp` | C, but "hit and won" is stored only when staying would have lost. |
| `habit/ModelH.lisp` | Memory searched by starting total; production compilation turns repeated decisions into habit rules; reward every hand. |
| `habit/ModelH_nc.lisp` | H with compilation off (no habits). |
| `habit/ModelH2.lisp`, `ModelH2_nc.lisp` | H with memory searched by total + opponent's card, and its control. |
| `habit/ModelH_alpha*.lisp`, `ModelH_egs*.lisp` | H with one utility parameter changed. |
| `curiosity/ModelHC.lisp` | H + Continue/Stop before every hand (Stop ends the game). |
| `curiosity/ModelHC_nc.lisp` | HC with compilation off (can never be curious). |
| `curiosity/ModelH2C.lisp` | H2 + Continue/Stop. |

### Harnesses

| File | Function | Used for |
| --- | --- | --- |
| `sweep.lisp` | `run-sweep` | First study: one row per game (needs `models/sweeps/` files) |
| `hands.lisp` | `run-hands` | First study, utility models: one row per hand |
| `play.lisp` | `run-games` | Steps 1-2 and C+: one row per hand, four opponents, opponent switches (`"default>reckless"`) |
| `mvm.lisp` | `run-pair` | Step 3: two models playing each other |
| `play-h.lisp` | `run-games-h` | Phases 1-2: adds habit columns |
| `play-h3.lisp` | `run-games-h3` | Phase 3: adds old-habit and utility columns |
| `play-h4.lisp` | `run-games-h4` | Phase 4: adds the frustration signal |
| `curiosity.lisp` | (loaded by play-c/play-c2) | Nagashima's curiosity reward on each new compiled rule |
| `play-c.lisp` | `run-games-c` | Curiosity C1, C3 part B1 |
| `play-c2.lisp` | `run-games-c2` | Curiosity C2-C3: Continue/Stop, game ends when Stop fires |

Opponents: `cautious` (hits below 13), `default` (below 15), `aggressive` (below 17),
`reckless` (always hits).

### Experiments

| Folder | Question |
| --- | --- |
| `00_conditions_and_parameters` | Which lessons help (A-D)? Effect of :rt, :ans, :mp; utility learning (includes per-game data) |
| `01_step1_opponents` | Do the results hold against four opponents? |
| `02_step2_opponent_switch` | How fast do models adapt when the opponent changes? |
| `03_step3_model_vs_model` | Models playing each other |
| `04_cplus` | Does fixing credit assignment for "hit and won" help? |
| `05_phase1_habits` | Do habits form, and do they depend on the opponent? |
| `06_phase2_improving_h` | Memory by total + card; what limits habit share; the same-card measure |
| `07_phase3_habits_after_switch` | Do habits slow re-adaptation? |
| `08_phase4_frustration` | Does frustration help re-adaptation? |
| `09_curiosity` | Nagashima's curiosity mechanism: C1 learning, C2 quitting, C3 levels and switch |

Run instructions in the experiment folders (`RUN*.txt`) were written for the per-step file
packages, so their paths look like `.../phase1/harness/...`. In this repository, use
`harness/` and `models/<group>/` instead. Step 1 used an earlier version of `play.lisp`
(kept as `experiments/01_step1_opponents/play_step1_version.lisp`); the current
`harness/play.lisp` gives the same results for Step 1 calls.

**Raw simulation output is not included** (about 1 GB of per-hand CSV files). Every
reported number comes from the summary CSVs in `experiments/*/results/`, and every run can
be regenerated with the commands in the `RUN*.txt` files.

## Main measures

- **Win rate** per game; a tie or a double bust counts as a loss. SE = SD of per-game
  values / sqrt(games).
- **Same-card measure ("vs stay")**: win rate minus what always staying would have won on
  the same cards. It removes card luck when comparing models.
- **Habit share**: share of hands decided by a compiled rule.
- **Adaptation** after a switch: change in hit rate at totals 12-16 toward the new opponent.

## Credits

- The 1-hit Blackjack game and tutorial models are from the ACT-R tutorial (Units 5-7),
  ACT-R by John R. Anderson's group at Carnegie Mellon University: http://act-r.psy.cmu.edu
- `harness/curiosity.lisp` adapts the curiosity function from Kazuma Nagashima's
  CuriosityAgents repository (https://github.com/AcmlNagashima/CuriosityAgents,
  `act-r/util.lisp`), described in Nagashima, Morita & Takeuchi (ICCM 2021; Frontiers in
  Artificial Intelligence, 2024) and Nagashima & Morita (HAI 2024).

## AI assistance

Claude (Anthropic) was used to help write the simulation harnesses and analysis code and to
check the analyses. The study was designed with Prof. Morita; all simulations were run,
replicated, and verified by the author (Muhammad Hammad Ijaz).

## License

Not yet chosen. Note that the CuriosityAgents repository has no license file; however, this study is being conducted under the supervision of Prof. Junya Morita.
