
(define (domain car)

    (:requirements
        :strips
        :fluents
        :negative-preconditions
        :time
    )

    (:predicates
        (running)
        (stopped)
        (engineBlown)
        (transmission_fine)
        (goal_reached)
    )

    (:functions
        (d)
        (v)
        (a)
        (up_limit)
        (down_limit)
        (running_time)
    )

    ;; Continuous process
    (:process moving
        :parameters ()
        :precondition
            (and
                (running)
            )
        :effect
            (and
                (increase (v) (* #t (a)))
                (increase (d) (* #t (v)))
                (increase (running_time) (* #t 1))
            )
    )

    ;; Instantaneous action: accelerate
    (:action accelerate
        :parameters ()
        :precondition
            (and
                (running)
                (< (a) (up_limit))
            )
        :effect
            (and
                (increase (a) 1)
            )
    )

    ;; Instantaneous action: decelerate
    (:action decelerate
        :parameters ()
        :precondition
            (and
                (running)
                (> (a) (down_limit))
            )
        :effect
            (and
                (decrease (a) 1)
            )
    )

    ;; PDDL+ event: engine explosion
    (:event engineExplode
        :parameters ()
        :precondition
            (and
                (running)
                (>= (a) 1)
                (>= (v) 100)
            )
        :effect
            (and
                (not (running))
                (engineBlown)
                (assign (a) 0)
            )
    )

    ;; Instantaneous action: stop
    (:action stop
        :parameters ()
        :precondition
            (and
                (= (v) 0)
                (>= (d) 30)
                (not (engineBlown))
            )
        :effect
            (and
                (goal_reached)
            )
    )

)

