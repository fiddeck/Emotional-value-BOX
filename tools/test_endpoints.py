"""端点推导单测：确认 DASHSCOPE_BASE_URL(/api/v1) 与 OPENAI_BASE_URL(/v1) 都拼对。

不联网，只校验字符串规则。
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core import llm  # noqa: E402

CASES = [
    # (OPENAI_BASE_URL, DASHSCOPE_BASE_URL, 期望候选顺序)
    (
        "https://gw.example.com/v1",
        "https://gw.example.com/api/v1",
        [
            "https://gw.example.com/v1/chat/completions",
            "https://gw.example.com/api/v1/services/aigc/text-generation/generation",
            "https://gw.example.com/api/v1/chat/completions",
        ],
    ),
    (
        "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "https://dashscope.aliyuncs.com/api/v1",
        [
            "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions",
            "https://dashscope.aliyuncs.com/compatible-mode/api/v1/services/aigc/text-generation/generation",
            "https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation",
            "https://dashscope.aliyuncs.com/api/v1/chat/completions",
        ],
    ),
    (
        "",
        "https://gw.example.com/api/v1",
        [
            "https://gw.example.com/api/v1/services/aigc/text-generation/generation",
            "https://gw.example.com/api/v1/chat/completions",
        ],
    ),
    (
        "https://gw.example.com/v1/",
        "",
        [
            "https://gw.example.com/v1/chat/completions",
            "https://gw.example.com/api/v1/services/aigc/text-generation/generation",
        ],
    ),
]


def main() -> int:
    failed = 0
    for openai_base, dash_base, expected in CASES:
        os.environ.pop("OPENAI_BASE_URL", None)
        os.environ.pop("DASHSCOPE_BASE_URL", None)
        if openai_base:
            os.environ["OPENAI_BASE_URL"] = openai_base
        if dash_base:
            os.environ["DASHSCOPE_BASE_URL"] = dash_base
        got = [url for url, _ in llm.endpoint_candidates()]
        ok = got == expected
        failed += 0 if ok else 1
        print(f"{'PASS' if ok else 'FAIL'}  openai={openai_base or '-'} dash={dash_base or '-'}")
        if not ok:
            for u in got:
                print("    got     ", u)
            for u in expected:
                print("    expected", u)

    # 缺环境变量时应明确报错而不是瞎猜
    os.environ.pop("OPENAI_BASE_URL", None)
    os.environ.pop("DASHSCOPE_BASE_URL", None)
    empty_ok = llm.endpoint_candidates() == []
    failed += 0 if empty_ok else 1
    print(f"{'PASS' if empty_ok else 'FAIL'}  两个地址都缺失时返回空列表")

    print(f"\n{len(CASES) + 1} cases, {failed} failed")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
