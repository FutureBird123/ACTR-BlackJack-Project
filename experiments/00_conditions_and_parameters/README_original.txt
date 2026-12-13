ACT-R 1-hit Blackjack study: models, harness and simulation results
Muhammad Hammad Ijaz, November 2026

All models are for the ACT-R tutorial Unit 5 game (1-hit Blackjack) and use
the Unit 5 game code (onehit.lisp), loaded before any model file.
Default opponent only (hits on 14 or less).


1. FOLDERS
==========

models/conditions/   The four learning conditions
  ModelA.lisp        The lab file, unchanged. All feedback productions fail to
                     load (unbound =c), so the model always stays.
  ModelB.lisp        A with the load errors fixed. Learns from hit+win,
                     stay+win and stay+lose.
  ModelC.lisp        B + results-hit-bust (bust -> learn "s").
  ModelD.lisp        C + results-hit-lose (hit and lose -> learn "s").
  All four: :ans .2 :mp 10.0 :rt -60.
  Note: results-should-hit-stay-win handles stay+win. The name is kept so the
  code matches the runs.

models/sweeps/       Model C (and D) with counting lines, for sweep.lisp
  ModelC_instr.lisp  Model C plus three !eval! lines that only count:
                     cant-remember-game -> (incf *fails*)
                     remember-game      -> (count-key =act)
                     results-hit-bust   -> (incf *busts*)
  ModelC_rt-60.lisp, ModelC_rt-10.lisp, ModelC_rt-8.lisp, ModelC_rt-7.lisp,
  ModelC_rt-5.lisp, ModelC_rt0.lisp,
  ModelC_ans0.1.lisp, ModelC_ans0.4.lisp, ModelC_mp5.lisp, ModelC_mp20.lisp
                     Copies of ModelC_instr.lisp. Only the sgp line differs.
  ModelD_instr.lisp  Model D with the same three counting lines.

models/utility/      Utility learning on two competing bust productions
  ModelC_U.lisp      Model C, but results-hit-bust is replaced by:
                       results-bust-cautious -> learn "s"
                       results-bust-persist  -> learn "h"
                     Both match every bust. :ul t :egs 5 :alpha .2.
                     Both start at :u 45. Reward 100 on the two win
                     productions. Lines (note-start), (note-act), (note-bust)
                     only record data for hands.lisp.
  ModelC_U0.lisp     Control. Same file with :ul nil, so the choice between
                     the two bust productions is random (50/50).
  ModelC_U_egs2.5.lisp, ModelC_U_egs10.lisp,
  ModelC_U0_egs2.5.lisp, ModelC_U0_egs10.lisp
                     Same as above. Only :egs differs.

harness/
  sweep.lisp         run-sweep: one CSV row per game.
  hands.lisp         run-hands: one CSV row per hand.

data/sweeps/         Output of run-sweep, 500 games each
  sweep_rt-60.csv ... sweep_rt0.csv   :rt sweep (sweep_rt-60 = Model C)
  sweep_ans0.1.csv, sweep_ans0.4.csv  :ans sweep (baseline = sweep_rt-60)
  sweep_mp5.csv, sweep_mp20.csv       :mp sweep (baseline = sweep_rt-60)
  sweep_D.csv                         Model D

data/utility/        Output of run-hands, 500 games x 100 hands each
  hands_U.csv, hands_U0.csv                     :egs 5
  hands_U_egs2.5.csv, hands_U0_egs2.5.csv       :egs 2.5
  hands_U_egs10.csv, hands_U0_egs10.csv         :egs 10


2. HOW TO RUN
=============

Every game starts with (reset), so every game is a fresh model. Parameters
set at the prompt are lost at reset, so each setting has its own file.
Both functions append to the CSV file, so use a new file name for each run.

  ;; per-game sweep
  (load "onehit.lisp")
  (load "harness/sweep.lisp")
  (load "models/sweeps/ModelC_rt-10.lisp")
  (run-sweep "C_rt-10" 500 "sweep_rt-10.csv")

  ;; per-hand utility runs
  (load "harness/hands.lisp")
  (load "models/utility/ModelC_U.lisp")
  (run-hands "U" 500 "hands_U.csv")


3. CSV COLUMNS
==============

sweep_*.csv (one row per game of 100 hands)
  variant, game            run label, game number (1-500)
  ans, mp, rt              parameters read from the model during the run
  blk1..blk4               model wins in hands 1-25, 26-50, 51-75, 76-100
  wins, opp_wins,          the game's tallies, from onehit-hands
  both_bust, ties          (opp_wins includes hands where the model busted)
  hits                     hands where the model pressed "h"
  model_busts              hands where the model busted
  failures                 retrieval failures (hand 1 always fails)
  chunks_h, chunks_s       learned-info chunks with action "h" / "s" at the end

hands_*.csv (one row per hand)
  variant, game, hand
  mstart                   the model's two-card starting total
  act                      h, s, or fail (retrieval failed, so the model stayed)
  bust                     cautious or persist when the model busted, else empty
  outcome                  win, lose, tie, or both_bust
  u_cautious, u_persist    utilities of the two bust productions after the hand


4. NOTES ON THE UTILITY SETTINGS
================================

- One hand takes about 20 s of model time. ACT-R reduces a reward by the time
  since a production fired, so a reward of 20 was used up within one hand.
  A reward of 100 keeps a win within about 5 hands positive.
- The expected value of a bust production is about 100 - 20 s x 2.7 hands
  = 46. Starting both at 0 let the first rewarded production win every later
  choice in that game, so both start at 45.
- Losses give no reward. A bust production gets credit at the next win.


5. MAIN RESULTS (win rate SE about 0.002 at 500 games)
======================================================

Conditions:  A 0.334, B 0.325, C 0.381, D 0.364

:rt sweep (Model C)
  rt     win rate   retrieval failures   hits/100   busts/100
  -60    0.381       1%                  58         16.3
  -10    0.372      20%                  44         14.9
  -8     0.353      32%                  37         14.2
  -7     0.348      42%                  31         12.7
  -5     0.334      64%                  19          8.7
  0      0.338     100%                   0          0

:ans 0.1 / 0.2 / 0.4: win rate 0.380 / 0.381 / 0.383 (no clear effect)
:mp  5 / 10 / 20:     win rate 0.378 / 0.381 / 0.384 (no reliable effect)

Model D: 46 hits and 15.0 busts per 100 (C: 58 and 16.3). D's hit count
varies less between games than C's, but its win rate does not.

Utility (U = learning, U0 = random choice)
  egs   repeats last bust choice   after a win on the     after first win   win rate
        U / U0                     next hand (U)          4+ hands later    U / U0
  2.5   0.87 / 0.49                0.93                   0.55              0.362 / 0.363
  5     0.76 / 0.50                0.82                   0.46              0.365 / 0.367
  10    0.65 / 0.50                0.70                   0.49              0.366 / 0.365

- Win-stay, lose-shift on the bust choice at every egs value (p < 0.001).
- Hit counts vary more between games in U than in U0 at every egs value.
- Win rate does not reliably vary more, and the average win rate is the same.
- Recent wins do not make "persist" more likely within a game.
