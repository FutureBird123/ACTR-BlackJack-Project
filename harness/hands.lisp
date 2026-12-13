;;; hands.lisp -- one CSV row per hand.
;;; Used with the utility model files in models/utility/.
;;; Example: (run-hands "U" 500 "hands_U.csv")

(defvar *h* nil)
(defun note-start (ms) (setf (getf *h* :mstart) ms))
(defun note-act (a)    (setf (getf *h* :act) a))
(defun note-bust (b)   (setf (getf *h* :bust) b))

(defun util (p) (caar (no-output (spp-fct (list p :u)))))

(defun outcome (tally)
  (cond ((= (first tally) 1) "win")
        ((= (third tally) 1) "both_bust")
        ((= (fourth tally) 1) "tie")
        (t "lose")))

(defun run-hands (variant games file)
  (let ((new (not (probe-file file))))
    (with-open-file (out file :direction :output
                         :if-exists :append :if-does-not-exist :create)
      (when new
        (format out "variant,game,hand,mstart,act,bust,outcome,u_cautious,u_persist~%"))
      (dotimes (g games)
        (reset)
        (dotimes (h 100)
          (setf *h* nil)
          (let ((tally (onehit-hands 1)))
            (format out "~a,~d,~d,~a,~a,~a,~a,~,3f,~,3f~%"
                    variant (1+ g) (1+ h)
                    (getf *h* :mstart) (getf *h* :act) (or (getf *h* :bust) "")
                    (outcome tally)
                    (util 'results-bust-cautious) (util 'results-bust-persist))))
        (force-output out)))))
