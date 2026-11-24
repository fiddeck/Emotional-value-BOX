"""自定义放松条目：千问现场生成的方案，落盘保存，最多 30 条。

存储位置优先级：
    AGENT_CUSTOM_STORE 环境变量指定的文件
    $AGENT_LOG_DIR/custom_items.json
    包内 ./custom_items.json（最后兜底，可能不可写）

约束
- 最多 30 条，超出后淘汰最旧的一条（FIFO）；
- 按名称去重，同名不重复添加；
- 只接受经过校验的字段（名称/价格/分类/标签/理由），模型不能塞任意结构。
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

LOG = logging.getLogger("agent.custom")

CAP = 30
_PRICE_TIERS = ((39, "mild"), (128, "moderate"), (600, "severe"))


def store_path() -> Path:
    env = os.environ.get("AGENT_CUSTOM_STORE")
    if env:
        return Path(env)
    log_dir = os.environ.get("AGENT_LOG_DIR")
    if log_dir:
        return Path(log_dir) / "custom_items.json"
    return Path(__file__).resolve().parent.parent / "custom_items.json"


def load() -> List[Dict[str, Any]]:
    path = store_path()
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text("utf-8"))
        return [it for it in data if isinstance(it, dict) and it.get("id")][:CAP]
    except Exception as exc:      # 损坏的缓存不应影响主流程
        LOG.warning("自定义库读取失败(%s)，按空库处理", exc)
        return []


def save(items: List[Dict[str, Any]]) -> None:
    path = store_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(items[:CAP], ensure_ascii=False, indent=2), "utf-8")
    except OSError as exc:
        LOG.warning("自定义库写入失败: %s", exc)


def tier_for_price(price: float) -> str:
    for bound, tier in _PRICE_TIERS:
        if price <= bound:
            return tier
    return "severe"


def make_id(name: str) -> str:
    digest = hashlib.sha1(name.strip().encode("utf-8")).hexdigest()[:8]
    return f"custom-{digest}"


def normalize(raw: Any) -> Optional[Dict[str, Any]]:
    """把一个模型给的条目校验成可存储的结构；不合法返回 None。"""
    if not isinstance(raw, dict):
        return None
    name = re.sub(r"\s+", "", str(raw.get("name") or ""))[:20]
    if not 1 <= len(name) <= 20:
        return None
    try:
        price = float(raw.get("price"))
    except (TypeError, ValueError):
        return None
    if not 0 <= price <= 600:
        return None
    try:
        heal = int(raw.get("heal_score") or 82)
    except (TypeError, ValueError):
        heal = 82
    heal = max(60, min(95, heal))

    category = re.sub(r"\s+", "", str(raw.get("category") or "千问定制"))[:10] or "千问定制"
    tags = raw.get("tags") or []
    if not isinstance(tags, list):
        tags = []
    tags = [re.sub(r"\s+", "", str(t))[:8] for t in tags if str(t).strip()][:3]
    why = re.sub(r"\s+", " ", str(raw.get("why") or "")).strip()[:60]

    return {
        "id": make_id(name),
        "name": name,
        "emoji": "✨",
        "tier": tier_for_price(price),
        "price": round(price, 1),
        "unit": "次",
        "category": category,
        "merchant": "千问为你定制",
        "duration_min": 60,
        "heal_score": heal,
        "tags": tags or ["定制", "一个人也能去"],
        "surprise": "这是千问为你想的一条，别处没有",
        "why": why or "它刚好贴合你此刻的状态。",
        "source": "qwen",
        "created_at": int(time.time()),
    }


def add_many(raw_items: Any) -> List[Dict[str, Any]]:
    """校验并入库，返回真正新增（非重复）的条目。"""
    current = load()
    existing_names = {it["name"] for it in current}
    added: List[Dict[str, Any]] = []

    for raw in raw_items if isinstance(raw_items, list) else []:
        item = normalize(raw)
        if not item or item["name"] in existing_names:
            continue
        existing_names.add(item["name"])
        current.append(item)
        added.append(item)
        if len(current) >= CAP:
            break

    if not added:
        return []

    # 超出上限时保留最新的 CAP 条
    current = current[-CAP:]
    save(current)
    LOG.info("custom items added=%d total=%d", len(added), len(current))
    return added


def brief(item: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": item["id"],
        "name": item["name"],
        "emoji": item.get("emoji", "✨"),
        "tier": item.get("tier", "moderate"),
        "price": item.get("price", 0),
        "unit": item.get("unit", "次"),
        "category": item.get("category", "千问定制"),
        "merchant": item.get("merchant", "千问为你定制"),
        "duration_min": item.get("duration_min", 60),
        "heal_score": item.get("heal_score", 82),
        "tags": item.get("tags", []),
        "surprise": item.get("surprise", ""),
        "why": item.get("why", ""),
        "source": "qwen",
    }
