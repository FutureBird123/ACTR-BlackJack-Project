;;; Model H2C: Model H2 (memory by total + opponent card) plus the Continue/Stop rules of Model HC.
;;; Model H2: Model H, but memory is searched by the starting total AND the opponent's
;;; face-up card. Habits are rules such as "total 15 and opponent shows 10 -> press h".
;;; Exact matches (same total and card) can be compiled; near matches never are.
;;; Everything else (lessons, rewards, :epl t :ul t :egs 1 :alpha .2) as in Model H.

(clear-all)

(define-model 1-hit-model 
    
  ;; do not change these parameters
  (sgp :esc t :bll .5 :ol t :sim-hook "1hit-bj-number-sims" 
       :cache-sim-hook-results t :er t :lf 0)
  
  ;; adjust these as needed
  (sgp :v nil :ans .2 :mp 10.0 :rt -60)
  ;; habit learning: production compilation + utility learning
  (sgp :epl t :ul t :egs 1 :alpha .2)
  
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

  (p start-total-card
     =goal>
       isa game-state
       state play
       mstart =t
       oc1 =oc
    ==>
     =goal>
       state retrieving
     +retrieval>
       isa learned-info
       mstart =t
       oc1 =oc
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

  ;; memory with the same total AND the same opponent card: compilable, so it can
  ;; become a habit such as "total 15 and opponent shows 10 -> press h"
  (p remember-exact
     =goal>
       isa game-state
       state retrieving
       mstart =t
       oc1 =oc
     =retrieval>
       isa learned-info
       mstart =t
       oc1 =oc
       action =act
     ?manual>
       state free
    ==>
     =goal>
       state nil
     +manual>
       cmd press-key
       key =act)

  ;; memory with a different total: used, never compiled
  (p remember-near-total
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

  ;; memory with the same total but a different opponent card: used, never compiled
  (p remember-near-card
     =goal>
       isa game-state
       state retrieving
       mstart =t
       oc1 =oc
     =retrieval>
       isa learned-info
       mstart =t
     - oc1 =oc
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
