;;; Model C+ ("would I have won anyway?")
;;; Identical to Model C except for two extra conditions in results-should-hit-win:
;;; after hitting and winning, the model stores "h" only if staying would have lost
;;; (the opponent did not bust, and its total was at least the model's two-card total).
;;; If staying would also have won, no lesson is stored for that hand.
;;; The model sees mstart, otot and oresult in its goal at the results stage, so this
;;; uses only information the model already has.

(clear-all)

(define-model 1-hit-model 
    
  ;; do not change these parameters
  (sgp :esc t :bll .5 :ol t :sim-hook "1hit-bj-number-sims" 
       :cache-sim-hook-results t :er t :lf 0)
  
  ;; adjust these as needed
  (sgp :v nil :ans .2 :mp 10.0 :rt -60)
  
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
  
  (p start
     =goal>
       isa game-state
       state start
       MC1 =c1
       MC2 =c2
       OC1 =c3
       mstart =c4     
    ==>
     =goal>
       state retrieving
     +retrieval>
       isa learned-info
       MC1 =c1
       MC2 =c2
       OC1 =c3
       mstart =c4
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
  
  (p remember-game
     =goal>
       isa game-state
       state retrieving
     =retrieval>
       isa learned-info
       action =act
     ?manual>
       state free
    ==>
     =goal>
       state nil
     +manual>
       cmd press-key
       key =act
     
     @retrieval>)
  
  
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
       ;; C+ only: learn "h" from a win only if hitting was needed to win.
       ;; Staying would have lost if the opponent did not bust and
       ;; the opponent's total was at least the model's two-card total.
     - oresult  bust
     >= otot    =c4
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

  (p clear-new-imaginal-chunk
     ?imaginal>
       state free
       buffer full
     ==>
     -imaginal>)
  )
