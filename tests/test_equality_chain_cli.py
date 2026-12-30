"""离线验证教程。单独运行 python -m unittest discover -s tests -p test_equality_chain_cli.py"""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class EqualityChainCliTest(unittest.TestCase):
    def test_documented_mock_repair(self):
        exercise = Path("docs/examples/equality_chain.lean")
        original = (ROOT / exercise).read_bytes()
        candidate = "by exact hxy.trans hyz"
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            log = out / "agent_runs.jsonl"
            run = subprocess.run(
                [
                    sys.executable, "src/agent.py", "solve", "--file", str(exercise),
                    "--theorem", "equality_chain", "--condition", "B",
                    "--provider", "mock", "--mock-candidate", candidate,
                    "--max-rounds", "1", "--timeout", "120",
                    "--cache", str(out / "requests.sqlite3"),
                    "--output-dir", str(out / "solutions"), "--log", str(log),
                ],
                cwd=ROOT, capture_output=True, timeout=300,
            )
            self.assertEqual((ROOT / exercise).read_bytes(), original)
            self.assertEqual(run.returncode, 0, (run.stdout, run.stderr))
            summary = json.loads(run.stdout.splitlines()[-1])
            self.assertIs(summary["compile_ok"], True)
            self.assertEqual(summary["provider"], "mock")
            self.assertEqual(summary["round"], 1)
            self.assertTrue(log.is_file())

            saved = out / "solutions/B/equality_chain__equality_chain.lean"
            proof = saved.read_text(encoding="utf-8")
            self.assertIn(candidate, proof)
            self.assertNotIn("sorry", proof)
            # 独立检查最终交付文件，避免仅验证内存中的候选。
            check = subprocess.run(
                ["lean", str(saved)], cwd=ROOT, capture_output=True, timeout=120,
            )
            self.assertEqual(check.returncode, 0, (check.stdout, check.stderr))
