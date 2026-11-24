"""情绪消费方案库：加载本地 catalog.json 并按情绪等级/预算/偏好筛选。

离线（没有模型）时也要有变化：候选不是"永远分数最高的那 3 个"，
而是在加权窗口里随机抽 3 个；种子由 (prompt, 第几次) 决定，可复现。
"""
from __future__ import annotations

import json
import random
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

ASSETS = Path(__file__).resolve().parent.parent / "assets"
CATALOG_FILE = ASSETS / "catalog.json"

WINDOW_FACTOR = 4      # 候选窗口 = 需要的数量 × 4，窗口内随机


@lru_cache(maxsize=1)
def load() -> Dict[str, Any]:
    if not CATALOG_FILE.exists():
        raise FileNotFoundError(f"缺少方案库: {CATALOG_FILE}")
    return json.loads(CATALOG_FILE.read_text("utf-8"))


def items() -> List[Dict[str, Any]]:
    return load()["items"]


def bonuses() -> List[str]:
    return load().get("bonuses", [])


def tier_meta(tier: str) -> Dict[str, str]:
    return load()["tiers"].get(tier, {"name": tier, "mood": ""})


def by_id(item_id: str) -> Optional[Dict[str, Any]]:
    for it in items():
        if it["id"] == item_id:
            return it
    return None


def _weighted_sample(pool: Sequence[Dict[str, Any]], k: int,
                     rng: random.Random) -> List[Dict[str, Any]]:
    """按权重不放回抽样：分数高的更容易被选到，但不保证必选。"""
    remaining = list(pool)
    chosen: List[Dict[str, Any]] = []
    while remaining and len(chosen) < k:
        weights = [max(1.0, float(it["heal_score"])) for it in remaining]
        total = sum(weights)
        r = rng.random() * total
        acc = 0.0
        pick = remaining[-1]
        for it, w in zip(remaining, weights):
            acc += w
            if r <= acc:
                pick = it
                break
        chosen.append(pick)
        remaining.remove(pick)
    return chosen


def select(level: str, budget: Optional[int] = None, keywords: Sequence[str] = (),
           limit: int = 3, pad: bool = True,
           seed: Optional[int] = None) -> List[Dict[str, Any]]:
    """按等级主选，预算与关键词做重排，再在加权窗口里随机抽。

    seed=None 时每次调用都不同；传入 seed 时结果可复现（同一句话同一次抽盒）。
    """
    pool = [it for it in items() if it["tier"] == level]
    if not pool:                       # 兜底：never empty
        pool = items()

    kw = [k for k in keywords if k]

    def score(it: Dict[str, Any]) -> float:
        s = float(it["heal_score"])
        if budget is not None:
            if it["price"] <= budget:
                s += 8
            else:
                s -= 60             # 超预算基本排除
        hay = (it["name"] + it["category"] + " " + " ".join(it["tags"]))
        s += 6 * sum(1 for k in kw if k in hay)
        return s

    ranked = sorted(pool, key=score, reverse=True)
    affordable = [it for it in ranked if budget is None or it["price"] <= budget]
    if not affordable:                 # 预算太低时退回零元方案
        affordable = [it for it in items() if it["price"] == 0]

    window = affordable[:max(limit * WINDOW_FACTOR, limit)]
    rng = random.Random(seed) if seed is not None else random.Random()
    chosen = _weighted_sample(window, limit, rng)

    if pad and len(chosen) < limit:    # 预算太紧时用免费/零元方案补位
        for it in items():
            if len(chosen) >= limit:
                break
            if it["price"] == 0 and it not in chosen:
                chosen.append(it)
    return chosen


def brief(item: Dict[str, Any]) -> Dict[str, Any]:
    """对外输出的字段裁剪，避免把内部备注泄给检测方。"""
    return {
        "id": item["id"],
        "name": item["name"],
        "emoji": item["emoji"],
        "tier": item["tier"],
        "price": item["price"],
        "unit": item["unit"],
        "category": item["category"],
        "merchant": item["merchant"],
        "duration_min": item["duration_min"],
        "heal_score": item["heal_score"],
        "tags": item["tags"],
        "surprise": item["surprise"],
        "why": item["why"],
    }
