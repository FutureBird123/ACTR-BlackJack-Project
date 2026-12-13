;;; curiosity.lisp -- Nagashima, Morita & Takeuchi's curiosity mechanism, ported to ACT-R 7.27.
;;;
;;; Their code (github.com/AcmlNagashima/CuriosityAgents, act-r/util.lisp) redefines the ACT-R
;;; function that sets up a NEWLY compiled production so that it
;;;   1. triggers a reward (the curiosity strength) at that moment: discovering a new pattern
;;;      is "fun", and the reward goes to every production that fired since the last reward;
;;;   2. does not copy the parents' :reward values into the new production.
;;; In ACT-R 7.27 this function is called only when a NEW production is created, not when an
;;; existing compiled production is re-created (production-compilation.lisp, line ~1823).
;;;
;;; *curiosity-reward* nil  -> no curiosity reward at all (plain Model H)
;;; *curiosity-reward* 12   -> reward 12 each time a new rule is compiled
;;; *curiosity-count*       -> number of curiosity rewards so far (read by the harness)

(defvar *curiosity-reward* nil)
(defvar *curiosity-count* 0)

(defun initialize-utility-for-compiled-production (new-p p1 p2)
  (when *curiosity-reward*
    (trigger-reward *curiosity-reward*)
    (incf *curiosity-count*))
  (let* ((at1 (production-at p1))
         (at2 (production-at p2))
         (at (max at1 at2)))
    (setf (production-at new-p) at)
    ;; (setf (production-reward new-p) reward)   ; not inherited, as in Nagashima's code
    (setf (production-u new-p) (car (no-output (sgp :nu))))))
