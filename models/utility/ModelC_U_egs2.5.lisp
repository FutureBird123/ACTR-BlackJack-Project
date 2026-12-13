;;; NOISE SENSITIVITY COPY: :egs 2.5 (everything else identical to ModelC_U.lisp)
;;; Model C_U: Model C with competing bust productions and utility learning.
;;; :ul t :egs 2.5 :alpha .2, both bust productions start at :u 45, reward 100 on wins.
;;; Declarative parameters unchanged (ans .2, mp 10.0, rt -60).

(clear-all)

(define-model 1-hit-model 
    
  ;; do not change these parameters
  (sgp :esc t :bll .5 :ol t :sim-hook "1hit-bj-number-sims" 
       :cache-sim-hook-results t :er t :lf 0)
  
  ;; adjust these as needed
  (sgp :v nil :ans .2 :mp 10.0 :rt -60 :ul t :egs 2.5 :alpha .2)
  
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
     !eval! (note-start =c4)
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
     !eval! (note-act "fail")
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
     !eval! (note-act =act)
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

 (p results-bust-cautious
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
   !eval! (note-bust "cautious")
   =goal>
     state nil
   +imaginal>
     mc1     =c1
     mc2     =c2
     oc1     =c3
     mstart  =c4
     mresult bust
     action  "s")

 (p results-bust-persist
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
   !eval! (note-bust "persist")
   =goal>
     state nil
   +imaginal>
     mc1     =c1
     mc2     =c2
     oc1     =c3
     mstart  =c4
     mresult bust
     action  "h")

  (spp results-bust-cautious :u 45)
  (spp results-bust-persist :u 45)
  (spp results-should-hit-win :reward 100)
  (spp results-should-hit-stay-win :reward 100)

  (p clear-new-imaginal-chunk
     ?imaginal>
       state free
       buffer full
     ==>
     -imaginal>)
  )
