"""把 Python 侧的情绪词表与方案库导出成小程序可用的 data.js。

单一数据源：core/emotion.py + assets/catalog.json。
改完 Python 侧后执行：python tools/gen_mp_data.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core import business, catalog, emotion  # noqa: E402

OUT = ROOT / "miniprogram" / "utils" / "data.js"

HEADER = """// 本文件由 tools/gen_mp_data.py 自动生成，请勿手工修改。
// 数据源：core/emotion.py（情绪词表）+ assets/catalog.json（方案库）
// 重新生成：python tools/gen_mp_data.py
"""


def main() -> int:
    payload = {
        "FAMILIES": {k: {"valence": v[0], "arousal": v[1], "words": list(v[2])}
                     for k, v in emotion.FAMILIES.items()},
        "NEGATED": emotion.NEGATED,
        "CRISIS_WORDS": list(emotion.CRISIS_WORDS),
        "INTENSIFIERS": list(emotion.INTENSIFIERS),
        "CHRONIC": list(emotion.CHRONIC),
        "SOFTENERS": list(emotion.SOFTENERS),
        "SEVERE_MARKERS": list(emotion.SEVERE_MARKERS),
        "LEVEL_RULES": [list(r) for r in emotion.LEVEL_RULES],
        "CATALOG": catalog.load(),
        "COPY": {
            "EMPATHY": business.EMPATHY_TEMPLATES,
            "ADVICE": business.ADVICE_TEMPLATES,
            "RITUALS": business.RITUALS,
            "CRISIS_REPLY": business.CRISIS_REPLY,
            "CRISIS_ACTIONS": business.CRISIS_ACTIONS,
            "HOTLINES": business.HOTLINES,
            "SYSTEM_PROMPT": business.SYSTEM_PROMPT,
        },
    }
    body = "module.exports = " + json.dumps(payload, ensure_ascii=False, indent=2) + ";\n"
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(HEADER + body, "utf-8")
    size = OUT.stat().st_size
    print(f"wrote {OUT} ({size} bytes, {len(payload['CATALOG']['items'])} items)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
