"""模型选品护栏测试：验证"模型可以改变排序，但不能越过白名单"。

三种 mock 行为各起一个端口，端到端跑 agent.py：
  model  模型给出 3 个合法 id（且顺序与规则不同）-> picks_source=model
  bad    模型编造不存在的 id              -> 必须退回 rules，仍输出 3 个合法方案
  empty  模型给空 picks                  -> 必须退回 rules

用法：python tools/test_picks_guardrail.py
"""
from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROMPT = "今天被领导当众批评了，觉得自己特别没用"


def wait_port(port: int, timeout: float = 10.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        with socket.socket() as s:
            s.settimeout(0.3)
            if s.connect_ex(("127.0.0.1", port)) == 0:
                return True
        time.sleep(0.2)
    return False


def run_case(mode: str, port: int) -> tuple[bool, str]:
    env = dict(os.environ, MOCK_MODE="ok", MOCK_PICKS=mode)
    server = subprocess.Popen([sys.executable, str(ROOT / "tools" / "mock_llm_server.py"), str(port)],
                              env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        if not wait_port(port):
            return False, "mock server 启动失败"
        run_env = dict(os.environ,
                       OPENAI_BASE_URL=f"http://127.0.0.1:{port}/v1",
                       DASHSCOPE_API_KEY="mock-key",
                       AGENT_LOG_DIR=str(ROOT / "logs"),
                       PYTHONIOENCODING="utf-8")
        proc = subprocess.run([sys.executable, str(ROOT / "agent.py"), "--prompt", PROMPT],
                              capture_output=True, text=True, encoding="utf-8",
                              env=run_env, cwd=str(ROOT), timeout=120)
        if proc.returncode != 0:
            return False, f"exit={proc.returncode}"
        data = json.loads(proc.stdout)
        cands = data.get("candidates") or []
        source = (data.get("meta") or {}).get("picks_source")

        catalog_ids = {it["id"] for it in json.loads(
            (ROOT / "assets" / "catalog.json").read_text("utf-8"))["items"]}
        bad_ids = [c["id"] for c in cands if c["id"] not in catalog_ids]

        if len(cands) != 3:
            return False, f"candidates={len(cands)}"
        if bad_ids:
            return False, f"候选里出现非法 id: {bad_ids}"

        if mode == "model":
            if source != "model":
                return False, f"picks_source={source}, 期望 model"
            # mock 故意倒序：第一个应是池内最后一个
            return True, f"source=model order={[c['id'] for c in cands]}"
        else:
            if source != "rules":
                return False, f"picks_source={source}, 期望 rules"
            return True, f"source=rules order={[c['id'] for c in cands]}"
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server.kill()


def main() -> int:
    cases = [("model", 18092), ("bad", 18093), ("empty", 18094)]
    failed = 0
    for mode, port in cases:
        ok, detail = run_case(mode, port)
        failed += 0 if ok else 1
        print(f"{'PASS' if ok else 'FAIL'}  {mode:<6} {detail}")
    print(f"\n{len(cases)} cases, {failed} failed")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
