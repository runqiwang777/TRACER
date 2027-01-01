"""同题改名应被排除，相关但不同的命题仍可检索。"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from retriever import Example, find_retrieval_leaks, retrieve


class QuantifierRetrievalTest(unittest.TestCase):
    def check_pair(self, left, right, same):
        target = f"theorem target {left} := by sorry"
        example = Example("candidate.lean", (), f"lemma candidate {right} := by sorry")
        leaks = find_retrieval_leaks([("target", target)], [example])
        self.assertEqual(bool(leaks), same)
        hits = retrieve("candidate", [example], target=target)
        self.assertEqual(bool(hits), not same)

    def test_injection(self):
        self.check_pair(
            "(α : Type) (g : (α → Prop) → α) : ¬ (∀ p q, g p = g q → p = q)",
            "(β : Type) (f : (β → Prop) → β) : ¬ (∀ u v, f u = f v → u = v)",
            True,
        )

    def test_nested_and_typed(self):
        for left, right in [
            ("∀ x : Nat, ∃ y, x = y", "∀ a : Nat, ∃ b, a = b"),
            ("∃ x y : Nat, x < y", "∃ u v : Nat, u < v"),
            ("∀ (n : Nat) (i : Fin n), ∃ j, i = j", "∀ (m : Nat) (k : Fin m), ∃ l, k = l"),
            ("(∀ x, P x) ∧ (∃ x, Q x)", "(∀ a, P a) ∧ (∃ b, Q b)"),
            ("∀ x, (∃ x, P x) ∧ Q x", "∀ a, (∃ b, P b) ∧ Q a"),
        ]:
            with self.subTest(left=left):
                self.check_pair(": " + left, ": " + right, True)

    def test_distinct_statements(self):
        for left, right in [
            ("∀ x y, R x y", "∀ x y, R y x"),
            ("∀ x, P x", "∃ x, P x"),
            ("∀ x, P x", "∀ y, Q y"),
            ("(∀ x, P x) ∧ Q x", "(∀ y, P y) ∧ Q y"),
            ("∀ x, ∃ x, R x x", "∀ a, ∃ b, R a b"),
            ("∀ x ∈ S, P x", "∀ x ∈ T, P x"),
            ("∀ x : Nat, P x", "∀ y : Int, P y"),
        ]:
            with self.subTest(left=left):
                self.check_pair(": " + left, ": " + right, False)
