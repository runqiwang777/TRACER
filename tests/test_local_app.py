"""本地界面的访问边界与真实 Lean 演示链路。"""

from __future__ import annotations

import http.client
import json
import sys
import tempfile
import threading
import time
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from local_app import AppState, agent_command, make_handler, prepare_task  # noqa: E402


class LocalAppTest(unittest.TestCase):
    def test_live_command_keeps_key_out_of_arguments_and_run_config(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "Example.lean"
            source.write_text("theorem Example.target : True := by trivial\n", encoding="utf-8")
            secret = "LOCAL_TEST_SECRET_123"
            config, key = prepare_task({
                "mode": "live", "file": str(source), "theorem": "Example.target",
                "condition": "C", "api_url": "https://api.deepseek.com/chat/completions",
                "model": "deepseek-flash", "api_key": secret,
            }, ROOT)
            command = agent_command(ROOT, config, Path(temp))
            self.assertEqual(key, secret)
            self.assertNotIn(secret, str(config) + str(command))
            self.assertIn("--api-key-stdin", command)
            self.assertIn("--retrieval-strategy", command)

    def test_live_rejects_insecure_or_embedded_credential_url(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "Example.lean"
            source.write_text("theorem target : True := by trivial\n", encoding="utf-8")
            base = {"mode": "live", "file": str(source), "theorem": "target",
                    "model": "model", "api_key": "secret"}
            for url in ("http://example.com/chat/completions",
                        "https://name:secret@example.com/chat/completions",
                        "https://example.com/chat/completions?key=secret"):
                with self.subTest(url=url), self.assertRaises(ValueError):
                    prepare_task({**base, "api_url": url}, ROOT)

    def test_http_offline_demo_compiles_and_downloads_solution(self):
        with tempfile.TemporaryDirectory() as temp:
            state = AppState(ROOT, Path(temp))
            server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(state))
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                def call(method, path, body=None, token=True):
                    connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=15)
                    headers = {"X-TRACER-Token": state.token} if token else {}
                    if body is not None:
                        headers["Content-Type"] = "application/json"
                        body = json.dumps(body)
                    connection.request(method, path, body=body, headers=headers)
                    response = connection.getresponse()
                    data = response.read()
                    status = response.status
                    connection.close()
                    return status, data

                status, page = call("GET", "/")
                self.assertEqual(status, 200)
                self.assertIn(state.token.encode(), page)
                status, _ = call("POST", "/api/start", {"mode": "demo"}, token=False)
                self.assertEqual(status, 403)
                status, data = call("POST", "/api/start", {"mode": "demo"})
                self.assertEqual(status, 200)
                run_id = json.loads(data)["id"]
                for _ in range(120):
                    status, data = call("GET", "/api/status?id=" + run_id)
                    self.assertEqual(status, 200)
                    result = json.loads(data)
                    if result["status"] != "running":
                        break
                    time.sleep(1)
                self.assertEqual(result["status"], "done", result["message"])
                self.assertEqual(len(result["rounds"]), 1)
                self.assertTrue(result["rounds"][0]["compile_ok"])
                status, proof = call("GET", "/api/solution?id=" + run_id)
                self.assertEqual(status, 200)
                self.assertIn(b"hqr (hpq hp)", proof)
                self.assertNotIn(b"sorry", proof)
            finally:
                for run_id in list(state.runs):
                    state.stop(run_id)
                server.shutdown()
                server.server_close()
                thread.join(timeout=5)


if __name__ == "__main__":
    unittest.main()

