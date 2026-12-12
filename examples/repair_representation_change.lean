-- tags: unsolved_goals representation_change function_extensionality simplification
-- 教学改写案例，源自本地修复先导 pilot-044（PhysLean）；命题与原题不同。
-- 失败示意：`by rfl` 不能消去加减项；先转换函数相等，再化简。
private def tracerCancelShift (f : Nat → Nat) : Nat → Nat := fun x => f x + x - x

example (f : Nat → Nat) : tracerCancelShift f = f := by
  funext x
  simp [tracerCancelShift]
