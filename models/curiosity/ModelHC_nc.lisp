;;; Model HC_nc (lowest level: no pattern discovery, compilation OFF):
;;; Model HC: Model H plus Nagashima's Continue/Stop decision (Step C2).
;;; At the start of every hand, "continue" (initial utility 10) competes with "stop".
;;; continue -> state play, and Model H's memory search (start-total) proceeds as before.
;;; stop -> state quit: the model presses no key and the harness ends the game.
;;; Both test ?goal> buffer full, a query that blocks production compilation (Unit 7: goal-
;;; style buffers do not compile across queries), so "continue" is never merged with the
;;; memory search into a new rule (which would also trigger a false curiosity reward).
;;; Stop's utility is set in the harness (calibrated, see PREDICTIONS_C2.txt).
;;; Model H: habit learning through production compilation (ACT-R tutorial Unit 7).
;;;
;;; Built from Model C. Changes:
;;;  1. Memory is searched by the starting total only (start-total), not by the exact cards.
;;;  2. remember-total presses the key from a memory with the SAME total. Because it reads
;;;     the total from the memory, compilation turns start-total + remember-total into a rule
;;;     such as "total 20 -> press s" (a habit), which no longer needs memory.
;;;  3. remember-near uses a memory with a different total (partial matching). It is never
;;;     compiled (slot tests with modifiers block compilation), so habits come only from
;;;     exact matches.
;;;  4. No @retrieval> line: buffer overwrites block compilation.
;;;  5. A reward on every hand (Unit 7): win 30, any loss 10 (results-hit-lose added so a
;;;     hit that loses also ends with a reward; it stores nothing, like Model C).
;;;  6. :epl t (compilation) :ul t (utility learning) :egs 1 :alpha .2.
;;; Lessons stored after each hand are exactly Model C's.

(clear-all)

(define-model 1-hit-model 
    
  ;; do not change these parameters
  (sgp :esc t :bll .5 :ol t :sim-hook "1hit-bj-number-sims" 
       :cache-sim-hook-results t :er t :lf 0)
  
  ;; adjust these as needed
  (sgp :v nil :ans .2 :mp 10.0 :rt -60)
  ;; habit learning: production compilation + utility learning
  (sgp :epl nil :ul t :egs 1 :alpha .2)
  
  ;; This type holds all the game info 
  
  (chunk-type game-state
	      mc1 
	      mc2 
	      mc3 
	      mstart
	      mtot mresult
	      oc1
	      oc2
	      oc3 ostart otot oresult
	      state)
  
  ;; This chunk-type should be modified to contain the information needed
  ;; for your model's learning strategy
  
  (chunk-type learned-info
	      mc1 
	      mc2
     	      oc1
	      mstart
	      mtot
	      ostart
	      mresult
	      action)
  
  ;; Declare the slots used for the goal buffer since it is
  ;; not set in the model defintion or by the productions.
  ;; See the experiment code text for more details.

 
  (declare-buffer-usage goal game-state :all)
  
  ;; Create chunks for the items used in the slots for the game
  ;; information and state


  (define-chunks win lose bust retrieving start results)
    
  ;; Provide a keyboard for the model's motor module to use
  (install-device '("motor" "keyboard"))
  
  (p continue
     =goal>
       isa game-state
       state start
     ?goal>
       buffer full
    ==>
     =goal>
       state play)

  (p stop
     =goal>
       isa game-state
       state start
     ?goal>
       buffer full
    ==>
     =goal>
       state quit)

  (spp continue :u 10)

  (p start-total
     =goal>
       isa game-state
       state play
       mstart =t
    ==>
     =goal>
       state retrieving
     +retrieval>
       isa learned-info
       mstart =t
     - action nil)

  (p cant-remember-game
     =goal>
       isa game-state
       state retrieving
     ?retrieval>
       buffer  failure
     ?manual>
       state free
    ==>
     =goal>
       state nil
     +manual>
       cmd press-key
       key "s")

  ;; memory with the same total: compilable, so it can become a habit
  (p remember-total
     =goal>
       isa game-state
       state retrieving
       mstart =t
     =retrieval>
       isa learned-info
       mstart =t
       action =act
     ?manual>
       state free
    ==>
     =goal>
       state nil
     +manual>
       cmd press-key
       key =act)

  ;; memory with a different total (partial match): used, but never compiled
  (p remember-near
     =goal>
       isa game-state
       state retrieving
       mstart =t
     =retrieval>
       isa learned-info
     - mstart =t
       action =act
     ?manual>
       state free
    ==>
     =goal>
       state nil
     +manual>
       cmd press-key
       key =act)

  (p results-should-hit-win
     =goal>
       isa game-state
       state results
       mresult =outcome
       MC1 =c1
       MC2 =c2
       - MC3 nil;
       OC1 =c3
       mstart =c4
       mresult  win
     ?imaginal>
       state free
    ==>
     !output! (I =outcome)
     =goal>
       state nil
     +imaginal>
       MC1 =c1
       MC2 =c2
       OC1 =c3
       mstart =c4
       mresult  win     
       action "h")

  (spp results-should-hit-win :u 10)

  (p results-should-hit-stay-win
     =goal>
       isa game-state
       state results
       ;Emresult =outcome
       MC1 =c1
       MC2 =c2
       MC3 nil;
       OC1 =c3
       mstart =c4
       mresult  win
     ?imaginal>
       state free
    ==>
     =goal>
       state nil
     +imaginal>
       MC1 =c1
       MC2 =c2
       OC1 =c3
       mstart =c4
       mresult  win     
       action "s")

  (spp results-should-hit-stay-win :u 10)


 (p results-stay-lose
     =goal>
       isa game-state
       state results
       ;mresult =outcome
       MC1 =c1
       MC2 =c2
       mc3 nil
       OC1 =c3
       mstart =c4     
       mresult lose
     ?imaginal>
       state free
    ==>
     =goal>
       state nil
     +imaginal>
       MC1 =c1
       MC2 =c2
       mc3 nil
       OC1 =c3
       mstart =c4     
       mresult lose
       action "h") 

 (p results-hit-bust
   =goal>
     isa game-state
     state   results
     mc1     =c1
     mc2     =c2
   - mc3     nil
     oc1     =c3
     mstart  =c4
     mresult bust
   ?imaginal>
     state free
  ==>
   =goal>
     state nil
   +imaginal>
     mc1     =c1
     mc2     =c2
     oc1     =c3
     mstart  =c4
     mresult bust
     action  "s")


  ;; Model C stores nothing after a hit that loses without busting.
  ;; This production stores nothing either; it only lets the hand end with a reward.
  (p results-hit-lose
     =goal>
       isa game-state
       state results
     - mc3 nil
       mresult lose
    ==>
     =goal>
       state nil)

  ;; one reward on every hand (Unit 7): win 30, any loss 10
  (spp results-should-hit-win :reward 30)
  (spp results-should-hit-stay-win :reward 30)
  (spp results-stay-lose :reward 10)
  (spp results-hit-bust :reward 10)
  (spp results-hit-lose :reward 10)

  (p clear-new-imaginal-chunk
     ?imaginal>
       state free
       buffer full
     ==>
     -imaginal>)
  )
