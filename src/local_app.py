"""只在本机开放的 TRACER 图形入口；实际修复仍由 agent.py 完成。"""

from __future__ import annotations

import argparse
import json
import os
import re
import secrets
import signal
import subprocess
import sys
import threading
import uuid
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit


ROOT = Path(__file__).resolve().parents[1]
THEOREM_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_'.]*\Z")
CONDITIONS = {"A", "B", "C", "D"}


def prepare_task(payload: dict, repo: Path) -> tuple[dict, str | None]:
    """只返回可记录的配置；密钥单独交给子进程的标准输入。"""
    if payload.get("mode") == "demo":
        demo = repo / "app" / "demo.lean"
        if not demo.is_file():
            raise ValueError("缺少 app/demo.lean，请从完整仓库启动")
        return {
            "mode": "demo", "file": demo, "theorem": "tracer_local_demo",
            "condition": "B", "max_rounds": 1, "timeout": 60.0,
        }, None
    if payload.get("mode") != "live":
        raise ValueError("请选择离线体验或实时修复")
    source = Path(str(payload.get("file", "")).strip()).expanduser().resolve()
    if source.suffix.lower() != ".lean" or not source.is_file():
        raise ValueError("请选择本机存在的 .lean 文件")
    theorem = str(payload.get("theorem", "")).strip()
    if not THEOREM_RE.fullmatch(theorem):
        raise ValueError("请输入目标定理名，例如 Demo.target")
    condition = str(payload.get("condition", "B"))
    if condition not in CONDITIONS:
        raise ValueError("修复条件必须是 A、B、C 或 D")
    url = str(payload.get("api_url", "")).strip()
    parsed = urlsplit(url)
    if (parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password
            or parsed.query or parsed.fragment):
        raise ValueError("API 地址必须是无凭据、无查询参数的 HTTPS 完整端点")
    model = str(payload.get("model", "")).strip()
    if not model or len(model) > 128:
        raise ValueError("请填写模型名称")
    key = str(payload.get("api_key", "")).strip()
    if not key:
        raise ValueError("API Key 不能为空")
    wire_api = str(payload.get("wire_api", "chat_completions"))
    if wire_api not in {"chat_completions", "responses"}:
        raise ValueError("不支持的 API 格式")
    try:
        max_rounds = int(payload.get("max_rounds", 3))
        max_tokens = int(payload.get("max_tokens", 12000))
        timeout = float(payload.get("timeout", 600))
        temperature = float(payload.get("temperature", 0))
    except (TypeError, ValueError) as exc:
        raise ValueError("轮数、token、超时和温度必须是数字") from exc
    if not 1 <= max_rounds <= 3 or not 128 <= max_tokens <= 393216:
        raise ValueError("轮数须为 1–3；输出上限须为 128–393216 token")
    if not 1 <= timeout <= 3600 or not 0 <= temperature <= 2:
        raise ValueError("Lean 单轮超时须为 1–3600 秒；温度须为 0–2")
    return {
        "mode": "live", "file": source, "theorem": theorem, "condition": condition,
        "max_rounds": max_rounds, "timeout": timeout, "api_url": url,
        "model": model, "wire_api": wire_api, "max_tokens": max_tokens,
        "temperature": temperature,
    }, key


def agent_command(repo: Path, config: dict, run_dir: Path) -> list[str]:
    """命令行不含密钥；每次运行使用独立日志、缓存和证明目录。"""
    command = [
        sys.executable, str(repo / "src" / "agent.py"), "solve",
        "--file", str(config["file"]), "--theorem", config["theorem"],
        "--condition", config["condition"],
        "--max-rounds", str(config["max_rounds"]), "--timeout", str(config["timeout"]),
        "--log", str(run_dir / "agent_runs.jsonl"),
        "--cache", str(run_dir / "requests.sqlite3"),
        "--output-dir", str(run_dir / "solutions"),
        "--examples-dir", str(repo / "examples"),
    ]
    if config["mode"] == "demo":
        command += [
            "--provider", "mock", "--mock-candidate",
            "by\n  intro hp\n  exact hqr (hpq hp)",
        ]
    else:
        command += [
            "--provider", "openai_compatible", "--api-key-stdin",
            "--api-url", config["api_url"], "--model", config["model"],
            "--wire-api", config["wire_api"],
            "--temperature", str(config["temperature"]),
            "--max-tokens", str(config["max_tokens"]),
        ]
        if config["condition"] == "C":
            command += ["--retrieval-strategy", "diagnostic"]
    return command


def _public_rounds(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    rounds = []
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            diagnostic = row.get("diagnostic") or {}
            rounds.append({
                "round": row.get("round"), "compile_ok": row.get("compile_ok"),
                "category": diagnostic.get("category", ""),
                "summary": str(diagnostic.get("summary", ""))[:2500],
                "candidate": str(row.get("candidate", ""))[:30000],
                "examples": [item.get("path", "") for item in row.get("retrieved_examples", [])],
                "usage": row.get("usage", {}),
                "generation_ms": row.get("generation_elapsed_ms"),
                "compile_ms": row.get("compile_elapsed_ms"),
            })
    return rounds[-3:]


class AppState:
    def __init__(self, repo: Path = ROOT, data_dir: Path | None = None):
        self.repo = repo.resolve()
        self.data_dir = (data_dir or self.repo / "results" / "local_app").resolve()
        self.token = secrets.token_urlsafe(32)
        self.lock = threading.Lock()
        self.runs: dict[str, dict] = {}

    def start(self, payload: dict) -> str:
        config, key = prepare_task(payload, self.repo)
        with self.lock:
            if any(item["status"] in {"running", "stopping"} for item in self.runs.values()):
                raise ValueError("已有任务正在运行，请等待或先停止")
            run_id = uuid.uuid4().hex
            run_dir = self.data_dir / run_id
            run_dir.mkdir(parents=True, exist_ok=False)
            self.runs[run_id] = {
                "status": "running", "config": config, "dir": run_dir,
                "process": None, "exit_code": None, "message": "正在启动修复进程",
            }
        threading.Thread(target=self._work, args=(run_id, key), daemon=True).start()
        return run_id

    def _work(self, run_id: str, key: str | None) -> None:
        item = self.runs[run_id]
        config = item["config"]
        env = os.environ.copy()
        env.pop("LEAN_PROOF_API_KEY", None)
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONUTF8"] = "1"
        try:
            with self.lock:
                if item["status"] == "stopping":
                    item["status"] = "stopped"
                    item["message"] = "任务已停止，未发出模型请求"
                    return
            flags = subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0
            process = subprocess.Popen(
                agent_command(self.repo, config, item["dir"]),
                cwd=self.repo, env=env, stdin=subprocess.PIPE if key is not None else subprocess.DEVNULL,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8",
                errors="replace", creationflags=flags, start_new_session=os.name != "nt",
            )
            with self.lock:
                item["process"] = process
                stop_now = item["status"] == "stopping"
                if not stop_now:
                    item["message"] = "模型与 Lean 正在处理；结果会逐轮显示"
            if stop_now:
                self._terminate(process)
            stdout, stderr = process.communicate(input=key if key is not None else None)
            # 命令行返回值 1 代表证明未通过，不等同于软件故障。
            last_line = next((line for line in reversed(stdout.splitlines()) if line.strip()), "")
            try:
                result = json.loads(last_line)
            except json.JSONDecodeError:
                result = {}
            with self.lock:
                item["exit_code"] = process.returncode
                if item["status"] == "stopping":
                    item["status"] = "stopped"
                    item["message"] = "任务已停止；已有轮次记录保留在本机"
                elif result.get("compile_ok") is True:
                    item["status"] = "done"
                    item["message"] = "Lean 编译通过，证明已保存"
                elif result:
                    item["status"] = "done"
                    item["message"] = "本次尝试未通过；请查看逐轮报错"
                else:
                    item["status"] = "error"
                    message = stderr or "修复进程异常退出"
                    item["message"] = message.replace(key, "[已隐藏密钥]")[-1500:] if key else message[-1500:]
        except Exception as exc:
            with self.lock:
                item["status"] = "error"
                message = str(exc)
                item["message"] = message.replace(key, "[已隐藏密钥]")[:1500] if key else message[:1500]
        finally:
            key = None

    def snapshot(self, run_id: str) -> dict:
        with self.lock:
            item = self.runs.get(run_id)
            if item is None:
                raise ValueError("找不到这个运行记录")
            public = {
                "id": run_id, "status": item["status"], "message": item["message"],
                "condition": item["config"]["condition"],
                "theorem": item["config"]["theorem"],
                "model": item["config"].get("model", "本地模拟"),
                "run_dir": str(item["dir"]),
            }
            run_dir = item["dir"]
        public["rounds"] = _public_rounds(run_dir / "agent_runs.jsonl")
        solutions = list((run_dir / "solutions").glob("*/*.lean"))
        if solutions:
            public["solution"] = str(solutions[0])
        return public

    def solution(self, run_id: str) -> Path:
        result = self.snapshot(run_id)
        if not result.get("solution"):
            raise ValueError("尚无通过 Lean 编译的证明文件")
        return Path(result["solution"])

    def stop(self, run_id: str) -> None:
        with self.lock:
            item = self.runs.get(run_id)
            if item is None:
                raise ValueError("找不到这个运行记录")
            if item["status"] not in {"running", "stopping"}:
                return
            item["status"] = "stopping"
            process = item["process"]
        if process is None or process.poll() is not None:
            return
        self._terminate(process)

    @staticmethod
    def _terminate(process: subprocess.Popen) -> None:
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"],
                           capture_output=True, check=False)
        else:
            os.killpg(process.pid, signal.SIGTERM)


def make_handler(state: AppState):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_args):
            return

        def _headers(self, status: int, content_type: str, length: int) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(length))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'")
            self.end_headers()

        def _send(self, status: int, body: bytes, kind: str = "application/json; charset=utf-8") -> None:
            self._headers(status, kind, len(body))
            self.wfile.write(body)

        def _json(self, status: int, value: dict) -> None:
            self._send(status, json.dumps(value, ensure_ascii=False).encode("utf-8"))

        def _authorized(self) -> bool:
            origin = f"http://127.0.0.1:{self.server.server_port}"
            host_ok = self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"
            token_ok = secrets.compare_digest(self.headers.get("X-TRACER-Token", ""), state.token)
            origin_ok = self.headers.get("Origin") in {None, origin}
            if host_ok and token_ok and origin_ok:
                return True
            self._json(403, {"ok": False, "error": "本机访问令牌或来源无效"})
            return False

        def do_GET(self):
            path = urlsplit(self.path)
            assets = {"/": ("index.html", "text/html; charset=utf-8"),
                      "/app.js": ("app.js", "text/javascript; charset=utf-8"),
                      "/style.css": ("style.css", "text/css; charset=utf-8")}
            if path.path in assets:
                if self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}":
                    return self._json(403, {"ok": False, "error": "仅支持本机访问"})
                filename, kind = assets[path.path]
                body = (state.repo / "app" / filename).read_bytes()
                if path.path == "/":
                    body = body.replace(b"__TRACER_TOKEN__", state.token.encode("ascii"))
                return self._send(200, body, kind)
            if not self._authorized():
                return
            run_id = parse_qs(path.query).get("id", [""])[0]
            try:
                if path.path == "/api/status":
                    return self._json(200, {"ok": True, **state.snapshot(run_id)})
                if path.path == "/api/solution":
                    solution = state.solution(run_id)
                    body = solution.read_bytes()
                    self.send_response(200)
                    self.send_header("Content-Type", "text/plain; charset=utf-8")
                    self.send_header("Content-Length", str(len(body)))
                    # HTTP 头只能安全使用 ASCII；页面脚本会设置实际下载文件名。
                    self.send_header("Content-Disposition", 'attachment; filename="tracer-proof.lean"')
                    self.send_header("Cache-Control", "no-store")
                    self.end_headers()
                    return self.wfile.write(body)
                return self._json(404, {"ok": False, "error": "未知地址"})
            except (ValueError, OSError) as exc:
                return self._json(400, {"ok": False, "error": str(exc)})

        def do_POST(self):
            if not self._authorized():
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                return self._json(400, {"ok": False, "error": "请求长度无效"})
            if not 0 < length <= 16384 or self.headers.get("Content-Type", "").split(";")[0] != "application/json":
                return self._json(400, {"ok": False, "error": "请求格式错误或过大"})
            try:
                body = json.loads(self.rfile.read(length))
                if not isinstance(body, dict):
                    raise ValueError("请求必须是对象")
                if self.path == "/api/start":
                    return self._json(200, {"ok": True, "id": state.start(body)})
                if self.path == "/api/stop":
                    state.stop(str(body.get("id", "")))
                    return self._json(200, {"ok": True})
                if self.path == "/api/pick-file":
                    code = ("import tkinter as tk\nfrom tkinter import filedialog\n"
                            "r=tk.Tk(); r.withdraw(); r.attributes('-topmost', True)\n"
                            "print(filedialog.askopenfilename(filetypes=[('Lean files','*.lean')]))\n"
                            "r.destroy()\n")
                    picked = subprocess.run([sys.executable, "-c", code], capture_output=True,
                                            text=True, encoding="utf-8", timeout=120, check=False)
                    if picked.returncode:
                        raise ValueError("文件对话框不可用，请直接粘贴 .lean 文件路径")
                    return self._json(200, {"ok": True, "file": picked.stdout.strip()})
                return self._json(404, {"ok": False, "error": "未知地址"})
            except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
                return self._json(400, {"ok": False, "error": str(exc)})

    return Handler


def main() -> int:
    parser = argparse.ArgumentParser(description="TRACER 本地演示软件")
    parser.add_argument("--port", type=int, default=0, help="默认选择空闲端口")
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    state = AppState()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(state))
    url = f"http://127.0.0.1:{server.server_port}/"
    print(f"TRACER 本地界面：{url}", flush=True)
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever(poll_interval=0.2)
    except KeyboardInterrupt:
        pass
    finally:
        for run_id in list(state.runs):
            state.stop(run_id)
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

