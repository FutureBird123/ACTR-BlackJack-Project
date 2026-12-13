;;; play.lisp -- one CSV row per hand, against a chosen opponent.
;;;
;;; Works with the model files as they are. Nothing needs to be added to them:
;;;  - the hand's result is read from the model's goal buffer after the hand
;;;  - the productions that fired are recorded with ACT-R's :cycle-hook
;;;    (ACT-R calls our function with each production's name as it fires)
;;;
;;; Load order:  onehit.lisp, then this file, then a model file.
;;; Example:     (run-games "C" "reckless" 500 "CvsReckless.csv")
;;; Switching:   (run-games "C" "default>reckless" 500 "CvsDefaultToReckless.csv" 200)
;;;              200 hands; default plays hands 1-100, reckless plays hands 101-200.
;;; Opponents:   "cautious"   hits on 12 or less  (threshold 13, as game13)
;;;              "default"    hits on 14 or less  (threshold 15, as game0)
;;;              "aggressive" hits on 16 or less  (threshold 17, as game17)
;;;              "reckless"   always hits         (as game-reckless)

;;; ---------------------------------------------------------------- opponents

(defvar *model-cards* nil "The three cards dealt to the model this hand, newest first.")

(defun logged-deck ()
  "The normal deck, but it remembers the model's cards. The third card is dealt
every hand even when the model stays, so we can see what hitting would have given."
  (let ((c (regular-deck)))
    (push c *model-cards*)
    c))

(defun set-opponent (name)
  "Set the game's global variables for one opponent. Both players use the normal deck."
  (setf *deck1* 'logged-deck
        *deck2* 'regular-deck
        *opponent-feedback* nil)
  (cond ((equal name "cautious")   (setf *opponent-rule* 'fixed-threshold *opponent-threshold* 13))
        ((equal name "default")    (setf *opponent-rule* 'fixed-threshold *opponent-threshold* 15))
        ((equal name "aggressive") (setf *opponent-rule* 'fixed-threshold *opponent-threshold* 17))
        ((equal name "reckless")   (setf *opponent-rule* 'always-hit))
        (t (error "Unknown opponent ~s" name))))

;;; ------------------------------------------------- recording what fired

(defvar *fired* nil "Names of the productions that fired during the current hand.")

(defun note-production (name)
  (push name *fired*))

(defun fired-p (name)
  (member name *fired*))

(defun lesson ()
  "The results-* production that fired this hand (the lesson the model stored), or empty."
  (let ((p (find-if (lambda (n) (search "RESULTS-" (symbol-name n))) *fired*)))
    (if p (string-downcase (symbol-name p)) "")))

;; The utility model files call these three functions for the old hands.lisp
;; harness. This harness does not need them, so they do nothing here.
(defun note-start (x) (declare (ignore x)) nil)
(defun note-act (x)   (declare (ignore x)) nil)
(defun note-bust (x)  (declare (ignore x)) nil)

;;; ------------------------------------------------------- reading the hand

(defun goal-slot (slot)
  (chunk-slot-value-fct (buffer-read 'goal) slot))

(defun outcome (tally)
  (cond ((= (first tally) 1) "win")
        ((= (third tally) 1) "both_bust")
        ((= (fourth tally) 1) "tie")
        (t "lose")))

(defun utility-or-blank (p)
  "Current utility of production p, or empty if the model has no such production."
  (if (member p (all-productions))
      (format nil "~,3f" (caar (no-output (spp-fct (list p :u)))))
      ""))

;;; ------------------------------------------------------------------ runner

(defun opponent-for-hand (opponent h hands)
  "OPPONENT is one name (\"reckless\") or two names joined by > (\"default>reckless\").
With two names, the first plays the first half of the game and the second plays the rest.
H counts from 0, so with 200 hands the switch comes at hand 101."
  (let ((split (position #\> opponent)))
    (cond ((null split) opponent)
          ((< h (floor hands 2)) (subseq opponent 0 split))
          (t (subseq opponent (1+ split))))))

(defun run-games (variant opponent games file &optional (hands 100))
  "Play GAMES games of HANDS hands. Each game starts from a fresh model (reset).
Appends one row per hand to FILE. The opponent column shows who played that hand."
  (let ((new (not (probe-file file)))
        (need-to-remove (add-key-monitor)))
    (with-open-file (out file :direction :output
                         :if-exists :append :if-does-not-exist :create)
      (when new
        (format out "variant,opponent,game,hand,mc1,mc2,card3,mstart,ostart,otot,action,failed,mresult,outcome,lesson,u_cautious,u_persist~%"))
      (dotimes (g games)
        (reset)                                   ; fresh model; parameters come back from the model file
        (sgp-fct (list :cycle-hook 'note-production))   ; reset clears the hook, so set it every game
        (dotimes (h hands)
          (setf *fired* nil *model-cards* nil)
          (set-opponent (opponent-for-hand opponent h hands))   ; set every hand, so a switch takes effect on time
          (let ((tally (onehit-hands 1)))
            (format out "~a,~a,~d,~d,~a,~a,~a,~a,~a,~a,~a,~a,~a,~a,~a,~a,~a~%"
                    variant (opponent-for-hand opponent h hands) (1+ g) (1+ h)
                    (goal-slot 'mc1) (goal-slot 'mc2) (first *model-cards*)   ; card3 = the hit card, dealt even if unused
                    (goal-slot 'mstart) (goal-slot 'ostart) (goal-slot 'otot)
                    (if (goal-slot 'mc3) "h" "s")           ; mc3 exists only if the model hit
                    (if (fired-p 'cant-remember-game) 1 0)   ; retrieval failed this hand
                    (string-downcase (princ-to-string (goal-slot 'mresult)))
                    (outcome tally)
                    (lesson)
                    (utility-or-blank 'results-bust-cautious)
                    (utility-or-blank 'results-bust-persist))))
        (force-output out)))
    (when need-to-remove (remove-key-monitor))
    file))
