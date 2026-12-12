-- tags: unsolved_goals iff two_directions conjunction rearrangement
-- 教学改写案例，源自本地修复先导 pilot-029（FLT）；命题与原题不同。
-- 双向命题需要分别解决两个方向，不能只证明正向。
example (p q r : Prop) : (p ∧ q ∧ r) ↔ ((r ∧ p) ∧ q) := by
  constructor
  · intro h
    exact ⟨⟨h.2.2, h.1⟩, h.2.1⟩
  · intro h
    exact ⟨h.1.2, h.2, h.1.1⟩
