-- tags: unsolved_goals local_hypotheses contradiction rewrite explicit_equations
-- 教学改写案例，源自本地修复先导 pilot-066（Equational Theories）；命题与原题不同。
-- 单独使用 h 0 无法解决矛盾；需要把局部等式逐条代入。
example (f : Nat → Nat) (h : ∀ n, f (f n) = n)
    (h0 : f 0 = 1) (h1 : f 1 = 2) : False := by
  have hx := h 0
  rw [h0, h1] at hx
  exact Nat.succ_ne_zero 1 hx
