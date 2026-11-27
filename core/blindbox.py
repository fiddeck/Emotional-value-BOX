"""从候选里抽一个。

种子由 (用户原话, 第几次抽, 排除列表) 决定：同一句话点「再抽一个」会换一个，
已经抽到过的会被排除；检测时同一条 prompt 配同一个 draw_index，结果可复现。
"""
from __future__ import annotations

import hashlib
import random
from typing import Any, Dict, List, Sequence

PITY_SCORE = 6.0          # 疗愈指数权重


def seed_for(prompt: str, draw_index: int = 0) -> int:
    key = f"{prompt.strip()}|{int(draw_index)}".encode("utf-8")
    return int(hashlib.sha256(key).hexdigest()[:16], 16)


def draw(candidates: Sequence[Dict[str, Any]], prompt: str,
         exclude_ids: Sequence[str] = (), draw_index: int = 0) -> Dict[str, Any]:
    """在候选池里按 heal_score 加权抽一个。

    exclude_ids 里的是"用户已经抽到过的"，被排除；全被排除时回退到全量。
    """
    pool: List[Dict[str, Any]] = [c for c in candidates if c["id"] not in set(exclude_ids)] \
        or list(candidates)
    if not pool:
        raise ValueError("盲盒候选池为空")

    weights = [max(1.0, c["heal_score"] - PITY_SCORE * i) for i, c in enumerate(pool)]
    rng = random.Random(seed_for(prompt, draw_index))
    return rng.choices(pool, weights=weights, k=1)[0]
