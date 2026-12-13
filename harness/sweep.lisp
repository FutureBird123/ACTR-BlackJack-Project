;;; sweep.lisp -- one CSV row per game (100 hands = 4 blocks of 25).
;;; Used with the instrumented model files in models/sweeps/ (ModelC_instr.lisp and its copies, ModelD_instr.lisp).
;;; Example: (run-sweep "C_rt-10" 500 "sweep_rt-10.csv")

(defvar *fails* 0)
(defvar *hits* 0)
(defvar *busts* 0)

(defun count-key (k)
  (when (equal k "h") (incf *hits*)))

(defun param (p)
  (first (no-output (sgp-fct (list p)))))

(defun count-chunks (act)
  (length (no-output (sdm-fct (list 'action act)))))

(defun run-sweep (variant games file)
  (let ((new (not (probe-file file))))
    (with-open-file (out file :direction :output
                         :if-exists :append :if-does-not-exist :create)
      (when new
        (format out "variant,game,ans,mp,rt,blk1,blk2,blk3,blk4,wins,opp_wins,both_bust,ties,hits,model_busts,failures,chunks_h,chunks_s~%"))
      (dotimes (g games)
        (reset)
        (setf *fails* 0 *hits* 0 *busts* 0)
        (let* ((blocks (loop repeat 4 collect (onehit-hands 25)))
               (totals (reduce (lambda (a b) (mapcar #'+ a b)) blocks)))
          (format out "~a,~d,~a,~a,~a,~{~d~^,~},~{~d~^,~},~d,~d,~d,~d,~d~%"
                  variant (1+ g) (param :ans) (param :mp) (param :rt)
                  (mapcar #'first blocks) totals
                  *hits* *busts* *fails*
                  (count-chunks "h") (count-chunks "s"))
          (force-output out))))))
