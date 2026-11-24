"""盲盒抽取：加权随机 + 可复现种子 + 可重抽。

抽盒结果由 (用户原话, 第几次抽, 排除列表) 共同决定：
- 同一个人同一句话，第一次抽和第 N 次抽结果不同（用户点「再抽一个」不会重复）；
- 检测环境给同一条 prompt、同一个 draw_index，结果可复现，便于核对；
- 已抽到过的方案会被排除，保证"再抽一个"确实换了一个。
"""
from __future__ import annotations

import hashlib
import random
from typing import Any, Dict, List, Sequence

PITY_SCORE = 6.0          # 疗愈指数权重，避免总是抽到最高分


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
