"""检测入口自测：按 assets/samples.json 逐条跑 agent.py 并校验契约。

校验项
1. 退出码必须为 0；
2. stdout 必须是可解析的单行 JSON 且 ok=true；
3. intent 符合预期；
4. 情绪等级符合预期（危机样本必须 crisis 且不出现消费推荐）；
5. 非危机样本必须给出 3 个候选与 1 个盲盒。

用法：python tools/selftest.py [--python agent.py]
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SAMPLES = ROOT / "assets" / "samples.json"


def run_case(entry: Path, prompt: str, log_dir: str, extra: list[str] | None = None) -> tuple[int, dict, str]:
    env = dict(os.environ, AGENT_LOG_DIR=log_dir, PYTHONIOENCODING="utf-8")
    proc = subprocess.run([sys.executable, str(entry), "--prompt", prompt] + list(extra or []),
                          capture_output=True, text=True, encoding="utf-8", env=env,
                          cwd=str(ROOT), timeout=600)
    out = (proc.stdout or "").strip()
    try:
        data = json.loads(out)
    except json.JSONDecodeError:
        data = {}
    return proc.returncode, data, (proc.stderr or "")[-400:]


def main() -> int:
    entry = ROOT / "agent.py"
    if "--python" in sys.argv:
        entry = ROOT / sys.argv[sys.argv.index("--python") + 1]

    samples = json.loads(SAMPLES.read_text("utf-8"))["samples"]
    log_dir = tempfile.mkdtemp(prefix="agentlog-")
    failed = 0

    # 契约零：--version
    v = subprocess.run([sys.executable, str(entry), "--version"],
                       capture_output=True, text=True, encoding="utf-8")
    meta = json.loads((ROOT / "agent.json").read_text("utf-8"))
    ok_version = v.returncode == 0 and v.stdout.strip() == meta["version"]
    print(f"{'PASS' if ok_version else 'FAIL'}  --version -> {v.stdout.strip()!r} (expect {meta['version']!r})")
    failed += 0 if ok_version else 1

    for s in samples:
        code, data, err = run_case(entry, s["prompt"], log_dir)
        problems = []
        if code != 0:
            problems.append(f"exit={code}")
        if not data.get("ok"):
            problems.append("ok!=true")
        if data.get("intent") != s["expect_intent"]:
            problems.append(f"intent={data.get('intent')} expect={s['expect_intent']}")
        level = (data.get("emotion") or {}).get("level")
        if s["expect_level"] and level != s["expect_level"]:
            problems.append(f"level={level} expect={s['expect_level']}")
        if s["expect_intent"] == "crisis":
            if data.get("blindbox") is not None or data.get("candidates"):
                problems.append("crisis 样本不应推荐消费")
        if s["expect_intent"] == "vent" and data.get("blindbox"):
            if not data["blindbox"].get("bonus"):
                problems.append("盲盒缺少 bonus")
        elif s["expect_intent"] == "custom":
            cands = data.get("candidates") or []
            if len(cands) != 3:
                problems.append(f"custom candidates={len(cands)}")
            if not any(c.get("source") in ("qwen", "local") for c in cands):
                problems.append("定制请求没有产出定制条目")
        elif s["expect_intent"] == "vent":
            cands = data.get("candidates") or []
            if len(cands) != 3:
                problems.append(f"candidates={len(cands)}")
            if len({c.get("id") for c in cands}) != len(cands):
                problems.append("候选 id 重复")
            if not all(c.get("reason") or c.get("why") for c in cands):
                problems.append("候选缺少理由")
            source = (data.get("meta") or {}).get("picks_source")
            if source not in ("model", "rules"):
                problems.append(f"picks_source={source}")
            if not data.get("blindbox"):
                problems.append("missing blindbox")

        status = "PASS" if not problems else "FAIL"
        failed += 0 if not problems else 1
        extra = f"  [{'; '.join(problems)}]" if problems else ""
        box = (data.get("blindbox") or {}).get("name")
        print(f"{status}  {s['id']:<3} {s['prompt'][:26]:<28} level={level} intent={data.get('intent')} box={box}{extra}")
        if problems and err:
            print("        stderr:", err.replace("\n", " | ")[-200:])

    # 重抽变化：同一句话连续 5 次 draw_index，结果不应全部相同
    ids = set()
    for i in range(5):
        _, d, _ = run_case(entry, samples[0]["prompt"], log_dir, ["--redraw", str(i)])
        box = d.get("blindbox") or {}
        if box.get("id"):
            ids.add(box["id"])
    ok_redraw = len(ids) >= 2
    failed += 0 if ok_redraw else 1
    print(f"{'PASS' if ok_redraw else 'FAIL'}  重抽变化 -> 5 次抽到 {len(ids)} 种结果 {sorted(ids)}")

    print(f"\n{len(samples) + 2} cases, {failed} failed")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
