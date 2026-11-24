#!/usr/bin/env python3
"""心屿盲盒 · 千问独立功能检测主入口。

用法
    python agent.py --version
    python agent.py --prompt "今天被领导当众批评了，觉得自己特别没用"

约定
- 成功退出码 0，失败非 0（参数错误 2，运行失败 1）；
- stdout 只输出一行业务 JSON（可解析），过程日志写 stderr 与 $AGENT_LOG_DIR/agent.log；
- 仅使用 Python 3.12 标准库，无第三方依赖，无需联网安装。
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
META_FILE = ROOT / "agent.json"
TIME_BUDGET_SEC = 25 * 60          # 留 5 分钟余量，守住 30 分钟硬限制

EXIT_OK, EXIT_FAIL, EXIT_USAGE = 0, 1, 2


def read_meta() -> dict:
    try:
        return json.loads(META_FILE.read_text("utf-8"))
    except Exception:
        return {}


def read_version() -> str:
    """版本号单一数据源：agent.json，保证与 --version 输出完全一致。"""
    return str(read_meta().get("version") or "0.0.0")


def setup_logging() -> logging.Logger:
    logger = logging.getLogger("agent")
    logger.setLevel(logging.INFO)
    logger.propagate = False
    if logger.handlers:                       # 幂等，避免重复写同一文件
        return logger
    fmt = logging.Formatter("%(asctime)s %(levelname)s [%(name)s] %(message)s")

    log_dir = os.environ.get("AGENT_LOG_DIR") or str(ROOT / "logs")
    try:
        Path(log_dir).mkdir(parents=True, exist_ok=True)
        fh = logging.FileHandler(Path(log_dir) / "agent.log", encoding="utf-8")
        fh.setFormatter(fmt)
        logger.addHandler(fh)
    except OSError:
        pass                                  # 日志目录不可写不应导致业务失败

    sh = logging.StreamHandler(sys.stderr)    # 过程信息走 stderr，不污染 stdout
    sh.setFormatter(fmt)
    logger.addHandler(sh)
    return logger


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="agent", add_help=True,
                                description="心屿盲盒 · 参赛作品独立功能检测入口")
    p.add_argument("--version", action="store_true", help="输出版本号并退出")
    p.add_argument("--prompt", type=str, default=None, help="自然语言业务指令（必填）")
    p.add_argument("--model", type=str, default=None, help="可选：指定白名单内模型")
    p.add_argument("--pretty", action="store_true", help="可选：缩进输出，便于人工阅读")
    p.add_argument("--redraw", type=int, default=0, metavar="N",
                   help="可选：第几次抽盒（默认 0；同一句话 + 不同 N 会抽到不同方案）")
    p.add_argument("--exclude", type=str, default="", metavar="IDS",
                   help="可选：逗号分隔的已抽到方案 id，抽盒时排除")
    p.add_argument("--selfcheck", action="store_true",
                   help="自检：按环境变量推导模型端点，逐个探测可用性后退出")
    return p


def force_utf8() -> None:
    """Windows 控制台默认 GBK 会让含 emoji/中文的 JSON 直接崩掉。
    Linux 检测环境本就是 UTF-8，这里只做一次幂等的强制统一。"""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
        except Exception:
            pass


def main(argv: list[str] | None = None) -> int:
    force_utf8()
    args = build_parser().parse_args(argv)

    # --version 优先：不初始化日志、不调用模型，保证纯净输出与 0 退出码
    if args.version:
        print(read_version())
        return EXIT_OK

    log = setup_logging()

    if args.selfcheck:
        sys.path.insert(0, str(ROOT))
        from core import llm
        report = llm.probe()
        print(json.dumps(report, ensure_ascii=False, indent=2))
        log.info("selfcheck ok=%s reason=%s", report.get("ok"), report.get("reason"))
        if report.get("ok"):
            return EXIT_OK
        # 缺少 Key 属于环境未就绪，与"端点不可用"区分开
        return EXIT_USAGE if report.get("reason") == "missing_api_key" else EXIT_FAIL

    started = time.monotonic()
    deadline = started + TIME_BUDGET_SEC

    if not args.prompt or not args.prompt.strip():
        log.error("缺少 --prompt 参数")
        print(json.dumps({"ok": False, "error": "missing --prompt",
                          "hint": "示例：--prompt \"我今天心情很差，想被安慰\""},
                         ensure_ascii=False))
        return EXIT_USAGE

    log.info("start version=%s python=%s prompt_len=%d",
             read_version(), sys.version.split()[0], len(args.prompt))
    try:
        sys.path.insert(0, str(ROOT))          # 保证随包模块可导入
        from core import business, llm

        if args.model:
            if args.model not in llm.ALLOWED_MODELS:
                raise ValueError(f"模型 {args.model} 不在允许列表")
            llm.DEFAULT_MODEL = args.model

        exclude = [x.strip() for x in (args.exclude or "").split(",") if x.strip()]
        result = business.handle(args.prompt, deadline=deadline,
                                 draw_index=max(0, args.redraw), exclude_ids=exclude)
        print(json.dumps(result, ensure_ascii=False,
                         indent=2 if args.pretty else None))
        log.info("done intent=%s elapsed=%.2fs",
                 result.get("intent"), time.monotonic() - started)
        return EXIT_OK

    except Exception as exc:                  # 统一兜底：任何失败都返回非 0
        log.exception("failed: %s", exc)
        print(json.dumps({"ok": False, "error": f"{type(exc).__name__}: {exc}"},
                         ensure_ascii=False))
        return EXIT_FAIL


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
