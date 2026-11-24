"""千问自定义放松条目：校验、入库、30 条上限、去重、参与候选。

端到端：起 mock（返回 1 条自定义），跑 agent.py 两次，验证
- 第一次新增并落盘；
- 第二次同名条目不重复入库；
- 自定义条目出现在 candidates 里，且 picks 能引用 custom:0；
- 非法条目被丢弃。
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
sys.path.insert(0, str(ROOT))

from core import custom_store  # noqa: E402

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


def run_agent(port: int, store_file: Path) -> dict:
    env = dict(os.environ,
               OPENAI_BASE_URL=f"http://127.0.0.1:{port}/v1",
               DASHSCOPE_API_KEY="mock-key",
               AGENT_LOG_DIR=str(ROOT / "logs"),
               AGENT_CUSTOM_STORE=str(store_file),
               PYTHONIOENCODING="utf-8")
    proc = subprocess.run([sys.executable, str(ROOT / "agent.py"), "--prompt", PROMPT],
                          capture_output=True, text=True, encoding="utf-8",
                          env=env, cwd=str(ROOT), timeout=120)
    if proc.returncode != 0:
        raise SystemExit("agent 执行失败: " + proc.stderr[-400:])
    return json.loads(proc.stdout)


def main() -> int:
    failed = 0

    def check(cond: bool, msg: str) -> None:
        nonlocal failed
        print(("PASS " if cond else "FAIL ") + msg)
        if not cond:
            failed += 1

    # ---- 单元：校验规则 ----
    check(custom_store.normalize({"name": "热可可", "price": 15}) is not None, "合法条目通过")
    check(custom_store.normalize({"name": "", "price": 15}) is None, "空名称被拒")
    check(custom_store.normalize({"name": "贵的东西", "price": 9999}) is None, "超价被拒")
    check(custom_store.normalize("not a dict") is None, "非对象被拒")

    # ---- 端到端 ----
    store_file = Path(tempfile.mkdtemp(prefix="custom-")) / "custom_items.json"
    env = dict(os.environ, MOCK_MODE="ok", MOCK_PICKS="model", MOCK_CUSTOM="1")
    server = subprocess.Popen([sys.executable, str(ROOT / "tools" / "mock_llm_server.py"), "18109"],
                              env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        if not wait_port(18109):
            print("FAIL mock 未启动")
            return 1

        first = run_agent(18109, store_file)
        names = [c["name"] for c in first.get("candidates", [])]
        check("便利店热可可" in names, "自定义条目进入候选: " + ", ".join(names))
        check(first.get("meta", {}).get("picks_source") == "model", "picks 来源为 model")
        check(store_file.exists(), "第一次运行写入了本地文件")
        saved = json.loads(store_file.read_text("utf-8"))
        check(len(saved) == 1 and saved[0]["name"] == "便利店热可可", "落盘内容正确")

        second = run_agent(18109, store_file)
        saved2 = json.loads(store_file.read_text("utf-8"))
        check(len(saved2) == 1, "同名条目不会重复入库（仍为 1 条）")
        check(second.get("meta", {}).get("custom_library_size") == 1, "库大小上报为 1")
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server.kill()

    # ---- 上限：写入 40 条只保留 30 ----
    many = Path(tempfile.mkdtemp(prefix="custom-cap-")) / "custom_items.json"
    os.environ["AGENT_CUSTOM_STORE"] = str(many)
    items = [{"name": f"条目{i}", "price": 10 + i, "why": "test"} for i in range(40)]
    custom_store.add_many(items)
    check(len(custom_store.load()) == 30, "超过 30 条时截断到 30")

    print(f"\n{failed} failed")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
