(set-logic QF_NRA)
(declare-fun dy () Real)
(declare-fun dx () Real)
(declare-fun y () Real)
(declare-fun x () Real)
(assert (let ((a!1 (= (- (* (+ x dx) (+ y dy)) (* x y)) (+ (* x dy) (* y dx) (* dx dy)))))
  (not a!1)))

(check-sat)
