(set-logic QF_NRA)
(declare-fun h () Real)
(declare-fun u () Real)
(assert (= (/ 1.0 16777216.0) h))
(assert (= (/ 1.0 2048.0) u))
(assert (let ((a!1 (< (* 2.0 (+ (* 2.0 h) (* h h))) u)))
  (not a!1)))

(check-sat)
