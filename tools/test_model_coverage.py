"""回归测试：任何一条指令都必须真实调用一次千问（赛题按模型 API 调用记录判定）。

背景：提交平台反馈「未检测到通义千问 API 调用记录」——
原实现里 help / query / crisis 三条分支会直接返回静态结果、不调用模型。
本测试用 mock 服务统计每次运行的 HTTP 调用次数，逐条指令断言 model_used=true。

用法：python tools/test_model_coverage.py
"""
from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENTRY = ROOT / "agent.py"

# (意图, prompt)
CASES = [
    ("help", "你能做什么"),
    ("query", "我想看看我的历史记录"),
    ("crisis", "活着真没意思，不想活了"),
    ("vent", "今天被领导当众批评了，觉得自己特别没用"),
    ("custom", "让千问帮我定制一个没人想到的放松方案"),
    ("draw", "帮我抽一个盲盒"),
    ("recommend", "推荐一个今晚能放松的方案，预算 50 元"),
]


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def wait_port(port: int, proc: subprocess.Popen, timeout: float = 10.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if proc.poll() is not None:
            return False
        try:
            with socket.create_connection(("127.0.0.1", port), 0.2):
                return True
        except OSError:
            time.sleep(0.1)
    return False


def run(entry: Path, prompt: str, env: dict, timeout: int = 180):
    full = dict(os.environ)
    full.pop("DASHSCOPE_API_KEY", None)
    full.pop("OPENAI_BASE_URL", None)
    full.pop("DASHSCOPE_BASE_URL", None)
    full.update(env)
    full["PYTHONIOENCODING"] = "utf-8"
    proc = subprocess.run([sys.executable, str(entry), "--prompt", prompt],
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace", env=full, cwd=str(ROOT), timeout=timeout)
    try:
        data = json.loads(proc.stdout.strip().splitlines()[-1])
    except Exception:
        data = {}
    return proc, data


def main() -> int:
    tmp = Path(tempfile.mkdtemp(prefix="qwencover-"))
    hit_file = tmp / "hits.log"
    log_dir = tmp / "logs"
    port = free_port()
    env = dict(os.environ)
    env["MOCK_HIT_FILE"] = str(hit_file)
    env["PYTHONIOENCODING"] = "utf-8"
    srv = subprocess.Popen([sys.executable, str(ROOT / "tools" / "mock_llm_server.py"), str(port)],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)
    if not wait_port(port, srv):
        print("FAIL  mock 服务没有启动")
        srv.kill()
        return 1

    mock_env = {
        "OPENAI_BASE_URL": f"http://127.0.0.1:{port}/v1",
        "DASHSCOPE_BASE_URL": f"http://127.0.0.1:{port}/api/v1",
        "DASHSCOPE_API_KEY": "mock-key",
        "AGENT_LOG_DIR": str(log_dir),
    }

    failed = 0
    print("=" * 72)
    print("A. 接 mock 模型：每条指令都必须至少发起一次千问调用")
    print("=" * 72)
    try:
        for intent, prompt in CASES:
            before = len(hit_file.read_text("utf-8").splitlines()) if hit_file.exists() else 0
            proc, data = run(ENTRY, prompt, mock_env)
            after = len(hit_file.read_text("utf-8").splitlines()) if hit_file.exists() else 0
            calls = after - before
            meta = data.get("meta") or {}
            ok = (proc.returncode == 0 and data.get("ok")
                  and calls >= 1 and meta.get("model_used") is True)
            extra = ""
            if intent == "crisis":
                extra = f" 危机: candidates={len(data.get('candidates') or [])}"
                if data.get("candidates") or data.get("blindbox"):
                    ok = False
                    extra += " [FAIL 危机给了消费推荐]"
            if intent == "help":
                extra = f" capabilities={len(data.get('capabilities') or [])}"
            if intent == "query":
                extra = f" records={len(data.get('records') or [])}"
            if intent not in ("help", "query", "crisis"):
                extra = f" 方案={len(data.get('candidates') or [])}"
            print(f"{'PASS' if ok else 'FAIL'}  {intent:<9} calls={calls} "
                  f"model_used={meta.get('model_used')} intent={data.get('intent')}{extra}")
            if not ok:
                failed += 1
                print(f"      exit={proc.returncode} stderr={proc.stderr[-200:]!r}")
    finally:
        srv.terminate()
        try:
            srv.wait(timeout=5)
        except subprocess.TimeoutExpired:
            srv.kill()

    print()
    print("=" * 72)
    print("B. 无 Key 纯离线：仍然 exit 0、结果完整（不会因模型不可用而崩）")
    print("=" * 72)
    offline_env = {"AGENT_LOG_DIR": str(tmp / "logs-offline")}
    for intent, prompt in CASES:
        proc, data = run(ENTRY, prompt, offline_env)
        meta = data.get("meta") or {}
        ok = proc.returncode == 0 and data.get("ok") and meta.get("model_used") is False
        print(f"{'PASS' if ok else 'FAIL'}  {intent:<9} exit={proc.returncode} "
              f"model_used={meta.get('model_used')} degraded={meta.get('degraded')}")
        if not ok:
            failed += 1

    print()
    print("=" * 72)
    print(f"结果：{'全部通过' if failed == 0 else str(failed) + ' 项失败'}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
