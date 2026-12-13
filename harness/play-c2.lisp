;;; play-c2.lisp -- play-c.lisp plus quitting (Step C2), for Model HC. Loads curiosity.lisp.
;;;   (run-games-c2 variant opponent games file hands curiosity stop-u)
;;;   stop-u: utility of the stop production (set after every reset).
;;;   When stop fires, that hand is recorded with quit = 1 and the game ends: the model played
;;;   (hand - 1) hands. If stop never fires, the game ends at HANDS (the time limit).
;;;   extra columns: quit, u_continue
;;;   extra columns: curious (curiosity rewards this hand), u_remember (utility of remember-total)
;;; Columns kept from play-h3.lisp:
;;;   old_habit  1 if the key was pressed by a compiled rule that already existed when
;;;              the second half of the game began (the switch point, hand HANDS/2 + 1)
;;;   u_start    utility of start-total (the memory-search rule) after the hand
;;; The snapshot is taken at the same hand in no-switch games, so they can be compared.
;;;
;;; Load order:  onehit.lisp, then this file, then a model file.
;;; Example:     (run-games-h "H" "reckless" 500 "HvsReckless.csv")
;;;              (run-games-h "H" "default>reckless" 500 "HvsDefaultToReckless.csv" 200)
;;;
;;; Extra columns compared with play.lisp:
;;;   decider   the production that pressed the key this hand (start-* rules
;;;             retrieve first, so the decider is the rule that used the memory,
;;;             or a compiled rule that pressed the key directly)
;;;   habit     1 if the decider is a compiled (learned) production, else 0
;;;   n_new     number of compiled productions the model has at the end of the hand
;;;   fired     every production that fired this hand, in order, joined with |

(load (merge-pathnames "curiosity.lisp" *load-truename*))

(defvar *model-cards* nil)
(defun logged-deck ()
  (let ((c (regular-deck))) (push c *model-cards*) c))

(defun set-opponent (name)
  (setf *deck1* 'logged-deck *deck2* 'regular-deck *opponent-feedback* nil)
  (cond ((equal name "cautious")   (setf *opponent-rule* 'fixed-threshold *opponent-threshold* 13))
        ((equal name "default")    (setf *opponent-rule* 'fixed-threshold *opponent-threshold* 15))
        ((equal name "aggressive") (setf *opponent-rule* 'fixed-threshold *opponent-threshold* 17))
        ((equal name "reckless")   (setf *opponent-rule* 'always-hit))
        (t (error "Unknown opponent ~s" name))))

(defvar *fired* nil)
(defvar *quit* nil)
(defvar *pre-switch* nil "Compiled rules that existed at the switch point.")
(defvar *original* nil "Productions written in the model file (captured after each reset).")
(defun note-production (name) (push name *fired*))
(defun fired-p (name) (member name *fired*))
(defun note-start (x) (declare (ignore x)) nil)
(defun note-act (x)   (declare (ignore x)) nil)
(defun note-bust (x)  (declare (ignore x)) nil)

(defun u-of (&rest names)
  "Utility of the first of NAMES the model has (H: start-total / remember-total;
H2: start-total-card / remember-exact), or empty."
  (let ((p (find-if (lambda (n) (member n (all-productions))) names)))
    (if p (format nil "~,3f" (caar (no-output (spp-fct (list p :u))))) "")))

(defun compiled-p (p) (not (member p *original*)))

(defun lesson ()
  (let ((p (find-if (lambda (n) (search "RESULTS-" (symbol-name n))) *fired*)))
    (if p (string-downcase (symbol-name p)) "")))

(defun decider ()
  "The production that pressed the key: the first production of the hand that is not
a start-* rule (those only ask memory), not cant-remember and not a results/clear rule."
  (let ((p (find-if (lambda (n)
                      (let ((s (symbol-name n)))
                        (not (or (and (>= (length s) 5) (string= (subseq s 0 5) "START"))
                                 (string= s "CONTINUE") (string= s "STOP")
                                 (search "RESULTS-" s) (search "CLEAR-" s)))))
                    (reverse *fired*))))
    (if p (string-downcase (symbol-name p)) "")))

(defun goal-slot (slot) (chunk-slot-value-fct (buffer-read 'goal) slot))
(defun outcome (tally)
  (cond ((= (first tally) 1) "win") ((= (third tally) 1) "both_bust")
        ((= (fourth tally) 1) "tie") (t "lose")))

(defun opponent-for-hand (opponent h hands)
  (let ((split (position #\> opponent)))
    (cond ((null split) opponent)
          ((< h (floor hands 2)) (subseq opponent 0 split))
          (t (subseq opponent (1+ split))))))

(defun run-games-c2 (variant opponent games file hands curiosity stop-u)
  (setf *curiosity-reward* curiosity)
  (let ((new (not (probe-file file)))
        (need-to-remove (add-key-monitor)))
    (with-open-file (out file :direction :output :if-exists :append :if-does-not-exist :create)
      (when new
        (format out "variant,opponent,game,hand,mc1,mc2,card3,mstart,ostart,otot,action,failed,mresult,outcome,lesson,decider,habit,n_new,old_habit,u_start,curious,u_remember,quit,u_continue,fired~%"))
      (dotimes (g games)
        (reset)
        (sgp-fct (list :cycle-hook 'note-production))
        (spp-fct (list 'stop :u stop-u))
        (setf *original* (copy-list (all-productions)) *pre-switch* nil *quit* nil)
        (dotimes (h hands)
          (when (and (plusp h) *quit*) (return))
          (setf *fired* nil *model-cards* nil *curiosity-count* 0)
          (when (= h (floor hands 2))
            (setf *pre-switch* (remove-if-not #'compiled-p (all-productions))))
          (set-opponent (opponent-for-hand opponent h hands))
          (let* ((tally (onehit-hands 1))
                 (d (decider))
                 (dsym (and (plusp (length d)) (intern (string-upcase d)))))
            (format out "~a,~a,~d,~d,~a,~a,~a,~a,~a,~a,~a,~a,~a,~a,~a,~a,~d,~d,~d,~a,~d,~a,~d,~a,~{~a~^|~}~%"
                    variant (opponent-for-hand opponent h hands) (1+ g) (1+ h)
                    (goal-slot 'mc1) (goal-slot 'mc2) (first *model-cards*)
                    (goal-slot 'mstart) (goal-slot 'ostart) (goal-slot 'otot)
                    (if (goal-slot 'mc3) "h" "s")
                    (if (fired-p 'cant-remember-game) 1 0)
                    (string-downcase (princ-to-string (goal-slot 'mresult)))
                    (outcome tally) (lesson) d
                    (if (and dsym (compiled-p dsym)) 1 0)
                    (count-if #'compiled-p (all-productions))
                    (if (and dsym (member dsym *pre-switch*)) 1 0)
                    (u-of 'start-total 'start-total-card)
                    *curiosity-count*
                    (u-of 'remember-total 'remember-exact)
                    (if (setf *quit* (fired-p 'stop)) 1 0)
                    (format nil "~,3f" (caar (no-output (spp-fct (list 'continue :u)))))
                    (mapcar (lambda (n) (string-downcase (symbol-name n))) (reverse *fired*)))))
        (force-output out)))
    (when need-to-remove (remove-key-monitor))
    file))

(defun show-compiled ()
  "Print every compiled production with its utility (call after a game)."
  (dolist (p (all-productions))
    (when (compiled-p p)
      (format t "~&~a  u=~,2f~%" p (caar (no-output (spp-fct (list p :u)))))
      (pp-fct (list p)))))
