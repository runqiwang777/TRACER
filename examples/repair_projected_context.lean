-- tags: unsolved_goals local_hypotheses projections congruence rewrite
-- 教学改写案例，源自本地修复先导 pilot-060（PFR）；命题与原题不同。
-- 总体等式要先传递到两个投影，才能完成目标。
example (p : Nat × Nat) (h : p = (0, 0)) : p.1 + p.2 = 0 := by
  have h₁ : p.1 = 0 := congrArg Prod.fst h
  have h₂ : p.2 = 0 := congrArg Prod.snd h
  rw [h₁, h₂]
