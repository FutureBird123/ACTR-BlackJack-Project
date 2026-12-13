;;; mvm.lisp -- two players in one game: model vs model (or model vs a fixed rule).
;;;
;;; Load order:  onehit.lisp, then this file. Do NOT load a model file yourself:
;;;              run-pair loads both players.
;;; Example:     (run-pair '("models/ModelC.lisp" "C") '("models/ModelD.lisp" "D") 500 "CvsD.csv")
;;;              (run-pair '("models/ModelC.lisp" "C") "default" 500 "CvsDefaultRule.csv")
;;;
;;; A player is either a list (model-file label) or the name of a fixed rule:
;;;   "cautious" "default" "aggressive" "reckless"  (the Step 1 opponents)
;;;
;;; How two models share one ACT-R session
;;;   Each model file starts with (clear-all), which deletes every model, and both
;;;   files call their model 1-hit-model. So the model files are not loaded with
;;;   (load ...). load-player reads the file, skips (clear-all), and defines the
;;;   model under a new name: p1 for the first player, p2 for the second.
;;;   The model files themselves are not changed.
;;;
;;; Each hand
;;;   1. Deal three cards to each player. The third card is used only if that player hits.
;;;   2. Each model sees its own two cards and the other player's first card.
;;;   3. Both models get 10 s (run together) to press h or s. A fixed rule just decides.
;;;   4. Score both hands. Each model sees the full result and gets 10 s to learn.
;;;   This is the same timing as onehit.lisp, so one hand is still 20 s of model time.

;;; ------------------------------------------------------------ loading players

(defun load-player (file name)
  "Define the model in FILE under the model name NAME, skipping (clear-all)."
  (with-open-file (in file)
    (loop for form = (read in nil :eof)
          until (eq form :eof)
          do (cond ((and (consp form) (eq (first form) 'clear-all)))            ; skip it
                   ((and (consp form) (eq (first form) 'define-model))
                    (define-model-fct name (cddr form)))                       ; same code, new name
                   (t (eval form))))))

(defun model-player-p (p) (consp p))
(defun player-label (p) (if (model-player-p p) (second p) p))

;;; ------------------------------------------------- recording keys and productions

(defvar *keys* nil "Alist: model name -> key pressed this hand.")
(defvar *fired2* nil "Alist: model name -> list of productions fired this hand.")

(defun mvm-key (model key)
  (when model (push (cons (string model) key) *keys*)))

(defun key-of (name)
  (cdr (assoc (string name) *keys* :test #'string-equal)))

(defun note-production2 (production)
  (push (cons (string (current-model)) production) *fired2*))

(defun fired-by (name)
  (loop for (m . p) in *fired2* when (string-equal m (string name)) collect p))

(defun lesson-of (name)
  (let ((p (find-if (lambda (n) (search "RESULTS-" (symbol-name n))) (fired-by name))))
    (if p (string-downcase (symbol-name p)) "")))

;; The utility model files call these for the old hands.lisp harness; nothing to do here.
(defun note-start (x) (declare (ignore x)) nil)
(defun note-act (x)   (declare (ignore x)) nil)
(defun note-bust (x)  (declare (ignore x)) nil)

(defun install-mvm-monitor ()
  (add-act-r-command "mvm-key" 'mvm-key "model-vs-model key monitor")
  (monitor-act-r-command "output-key" "mvm-key"))

(defun remove-mvm-monitor ()
  (remove-act-r-command-monitor "output-key" "mvm-key")
  (remove-act-r-command "mvm-key"))

;;; ------------------------------------------------------------ fixed rules

(defun rule-decides (rule cards)
  "What a fixed-rule player does with its two cards."
  (let ((s (score-cards cards)))
    (cond ((equal rule "cautious")   (if (< s 13) "h" "s"))
          ((equal rule "default")    (if (< s 15) "h" "s"))
          ((equal rule "aggressive") (if (< s 17) "h" "s"))
          ((equal rule "reckless")   "h")
          (t (error "Unknown rule ~s" rule)))))

;;; ------------------------------------------------- showing the game to one model

(defun show-cards-to (name own-cards other-card)
  "Same goal chunk as show-model-cards in onehit.lisp, put into model NAME."
  (with-model-eval name
    (if (buffer-read 'goal)
        (mod-focus-fct `(mc1 ,(first own-cards) mc2 ,(second own-cards) mc3 nil
                         mtot nil mstart ,(score-cards own-cards) mresult nil
                         oc1 ,other-card oc2 nil oc3 nil otot nil
                         ostart ,(score-cards (list other-card)) oresult nil
                         state start))
        (goal-focus-fct (car (define-chunks-fct
                                 `((isa game-state mc1 ,(first own-cards)
                                    mc2 ,(second own-cards)
                                    mstart ,(score-cards own-cards)
                                    oc1 ,other-card ostart ,(score-cards (list other-card))
                                    state start))))))))

(defun show-results-to (name mcards ocards mres ores)
  "Same goal chunk as show-model-results in onehit.lisp, put into model NAME."
  (with-model-eval name
    (if (buffer-read 'goal)
        (mod-focus-fct `(mc1 ,(first mcards) mc2 ,(second mcards)
                         mc3 ,(third mcards) mtot ,(score-cards mcards)
                         mstart ,(score-cards (subseq mcards 0 2))
                         mresult ,mres oc1 ,(first ocards)
                         oc2 ,(second ocards) oc3 ,(third ocards)
                         otot ,(score-cards ocards)
                         ostart ,(score-cards (list (first ocards)))
                         oresult ,ores state results))
        (goal-focus-fct (car (define-chunks-fct
                                 `((isa game-state mc1 ,(first mcards)
                                    mc2 ,(second mcards) mc3 ,(third mcards)
                                    mtot ,(score-cards mcards)
                                    mstart ,(score-cards (subseq mcards 0 2))
                                    mresult ,mres oc1 ,(first ocards)
                                    oc2 ,(second ocards) oc3 ,(third ocards)
                                    otot ,(score-cards ocards)
                                    ostart ,(score-cards (list (first ocards)))
                                    oresult ,ores state results))))))))

(defun utility-of (name p)
  "Utility of production P in model NAME, or empty if that model has no such production."
  (with-model-eval name
    (if (member p (all-productions))
        (format nil "~,3f" (caar (no-output (spp-fct (list p :u)))))
        "")))

;;; ------------------------------------------------------------------ one hand

(defun player-outcome (mine theirs)
  "Outcome for one player, given both players' final cards."
  (let ((mr (compute-outcome mine theirs))
        (or* (compute-outcome theirs mine)))
    (cond ((eq mr 'win) "win")
          ((and (eq mr 'bust) (eq or* 'bust)) "both_bust")
          ((and (not (eq mr 'bust)) (not (eq or* 'bust))
                (= (score-cards mine) (score-cards theirs))) "tie")
          (t "lose"))))

(defun play-hand (p1 p2)
  "Play one hand. Returns a list of values for the CSV row."
  (let* ((c1 (deal 'regular-deck))
         (c2 (deal 'regular-deck))
         (two1 (butlast c1))
         (two2 (butlast c2)))
    (setf *keys* nil *fired2* nil)
    ;; decisions
    (when (model-player-p p1) (show-cards-to 'p1 two1 (first c2)))
    (when (model-player-p p2) (show-cards-to 'p2 two2 (first c1)))
    (run-full-time 10)                                   ; both models decide in the same 10 s
    (let* ((a1 (if (model-player-p p1) (or (key-of 'p1) "s") (rule-decides p1 two1)))
           (a2 (if (model-player-p p2) (or (key-of 'p2) "s") (rule-decides p2 two2)))
           (f1 (if (string-equal a1 "h") c1 two1))       ; final cards
           (f2 (if (string-equal a2 "h") c2 two2))
           (r1 (compute-outcome f1 f2))
           (r2 (compute-outcome f2 f1)))
      ;; results
      (when (model-player-p p1) (show-results-to 'p1 f1 f2 r1 r2))
      (when (model-player-p p2) (show-results-to 'p2 f2 f1 r2 r1))
      (run-full-time 10)                                 ; both models learn in the same 10 s
      (flet ((side (name p cards final act res other-final)
               (list (first cards) (second cards) (third cards)
                     (score-cards (butlast cards)) (score-cards final)
                     (if (string-equal act "h") "h" "s")
                     (if (and (model-player-p p) (member 'cant-remember-game (fired-by name))) 1 0)
                     (string-downcase (princ-to-string res))
                     (player-outcome final other-final)
                     (if (model-player-p p) (lesson-of name) "")
                     (if (model-player-p p) (utility-of name 'results-bust-cautious) "")
                     (if (model-player-p p) (utility-of name 'results-bust-persist) ""))))
        (append (side 'p1 p1 c1 f1 a1 r1 f2)
                (side 'p2 p2 c2 f2 a2 r2 f1))))))

;;; ------------------------------------------------------------------ runner

(defparameter *side-cols* '("c1" "c2" "c3" "start" "total" "action" "failed" "result" "outcome" "lesson" "u_cautious" "u_persist"))

(defun run-pair (p1 p2 games file &optional (hands 100))
  "Play GAMES games of HANDS hands between P1 and P2. Both models start fresh each game.
Appends one row per hand to FILE: game, hand, then p1_... and p2_... columns."
  (clear-all)                                          ; remove any model left from before
  (when (model-player-p p1) (load-player (first p1) 'p1))
  (when (model-player-p p2) (load-player (first p2) 'p2))
  (let ((new (not (probe-file file))))
    (install-mvm-monitor)
    (unwind-protect
         (with-open-file (out file :direction :output :if-exists :append :if-does-not-exist :create)
           (when new
             (format out "p1,p2,game,hand,~{p1_~a~^,~},~{p2_~a~^,~}~%" *side-cols* *side-cols*))
           (dotimes (g games)
             (reset)                                   ; both models fresh
             (dolist (name '(p1 p2))                    ; reset clears hooks: set them every game
               (when (valid-model-name name)
                 (with-model-eval name (sgp-fct (list :cycle-hook 'note-production2)))))
             (dotimes (h hands)
               (format out "~a,~a,~d,~d,~{~a~^,~}~%"
                       (player-label p1) (player-label p2) (1+ g) (1+ h) (play-hand p1 p2)))
             (force-output out)))
      (remove-mvm-monitor))
    file))
