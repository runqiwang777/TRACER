-- tags: unsolved_goals typeclass local_instance context
-- 教学改写案例，源自本地修复先导 pilot-024（PFR）；命题与原题不同。
-- 缺少所需实例时，先在局部构造，再交给后续证明使用。
private class TracerValue where
  value : Nat

private def tracerRead [TracerValue] : Nat := TracerValue.value

example (n : Nat) : ∃ inst : TracerValue, @tracerRead inst = n := by
  letI : TracerValue := ⟨n⟩
  exact ⟨inferInstance, rfl⟩
