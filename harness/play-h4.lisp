;;; play-h4.lisp -- play-h3.lisp plus a frustration signal (Phase 4: emotion).
;;;
;;; After every hand:
;;;   recent  = short-term loss rate    recent <- recent + (loss - recent) / 5    (last ~5 hands)
;;;   usual   = long-term loss rate     usual  <- usual  + (loss - usual) / 50    (last ~50 hands)
;;;   frustration F = max(0, recent - usual): losing more than usual.  (A tie or bust is a loss.)
;;;   One ACT-R parameter is then set for the next hand:  value = base * (1 + gain * F)
;;;   where base is the model file's value. Both rates start at 0.5 in every game.
;;;
;;; (run-games-h4 variant opponent games file hands emotion gain)
;;;   emotion: nil (no emotion), :egs (utility noise), :ans (memory noise) or :alpha (utility
;;;   learning rate).  gain: 5 in Phase 4 (frustration 0.2 doubles the parameter).
;;; Extra columns: frustration, param (the value used for the NEXT hand).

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
(defvar *pre-switch* nil "Compiled rules that existed at the switch point.")
(defvar *original* nil "Productions written in the model file (captured after each reset).")
(defun note-production (name) (push name *fired*))
(defun fired-p (name) (member name *fired*))
(defun note-start (x) (declare (ignore x)) nil)
(defun note-act (x)   (declare (ignore x)) nil)
(defun note-bust (x)  (declare (ignore x)) nil)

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

(defun param-value (p) (car (no-output (sgp-fct (list p)))))

(defun run-games-h4 (variant opponent games file hands emotion gain)
  (let ((new (not (probe-file file)))
        (need-to-remove (add-key-monitor)))
    (with-open-file (out file :direction :output :if-exists :append :if-does-not-exist :create)
      (when new
        (format out "variant,opponent,game,hand,mc1,mc2,card3,mstart,ostart,otot,action,failed,mresult,outcome,lesson,decider,habit,n_new,old_habit,u_start,frustration,param,fired~%"))
      (dotimes (g games)
        (reset)
        (sgp-fct (list :cycle-hook 'note-production))
        (setf *original* (copy-list (all-productions)) *pre-switch* nil)
        (let* ((recent 0.5) (usual 0.5) (frust 0.0)
               (base (and emotion (param-value emotion))) (val base))
        (dotimes (h hands)
          (setf *fired* nil *model-cards* nil)
          (when (= h (floor hands 2))
            (setf *pre-switch* (remove-if-not #'compiled-p (all-productions))))
          (set-opponent (opponent-for-hand opponent h hands))
          (let* ((tally (onehit-hands 1))
                 (d (decider))
                 (dsym (and (plusp (length d)) (intern (string-upcase d))))
                 (loss (if (= (first tally) 1) 0 1)))
            (setf recent (+ recent (/ (- loss recent) 5.0))
                  usual  (+ usual  (/ (- loss usual) 50.0))
                  frust  (max 0.0 (- recent usual)))
            (when emotion
              (setf val (* base (+ 1 (* gain frust))))
              (sgp-fct (list emotion val)))
            (format out "~a,~a,~d,~d,~a,~a,~a,~a,~a,~a,~a,~a,~a,~a,~a,~a,~d,~d,~d,~a,~,3f,~a,~{~a~^|~}~%"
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
                    (format nil "~,3f" (caar (no-output (spp-fct (list 'start-total :u)))))
                    frust (if emotion (format nil "~,3f" val) "")
                    (mapcar (lambda (n) (string-downcase (symbol-name n))) (reverse *fired*))))))
        (force-output out)))
    (when need-to-remove (remove-key-monitor))
    file))

(defun show-compiled ()
  "Print every compiled production with its utility (call after a game)."
  (dolist (p (all-productions))
    (when (compiled-p p)
      (format t "~&~a  u=~,2f~%" p (caar (no-output (spp-fct (list p :u)))))
      (pp-fct (list p)))))
