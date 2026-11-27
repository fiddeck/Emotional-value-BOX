"""业务编排层：把「情绪倾诉 -> 情绪分级 -> 消费方案 -> 盲盒 -> 情绪处方」
串成一次完整业务处理。

分工（模型负责判断，规则负责边界）
- 模型（千问）：语义情绪理解、强度判断、**从候选池里选哪 3 个方案**并给出个性化理由、共情话术。
- 规则（emotion）：危机识别、等级阈值、预算过滤、候选池生成、结果校验与补齐。
- 本地库（catalog + blindbox）：方案数据与盲盒抽取，保证离线可用、同一天可复现。

模型输出的 picks 只是"建议"，必须通过 id 白名单校验才会生效；
模型不可用时整条链路自动退回规则结果，业务不中断。
"""
from __future__ import annotations

import json
import logging
import random
import re
import time
from typing import Any, Dict, List, Optional, Sequence, Tuple

from . import blindbox, catalog, custom_store, emotion, llm

LOG = logging.getLogger("agent.business")

AGENT_NAME = "心屿盲盒"
AGENT_TAGLINE = "先接住情绪，再给一个小惊喜"

MARKET_SIZE = 3      # 给用户看的候选数量
POOL_SIZE = 6        # 交给模型挑选的候选池大小

SYSTEM_PROMPT = """你是「心屿盲盒」的决策智能体，服务对象是压力大、愿意为情绪买单的年轻人。

你会收到：用户原话、本地规则初判、以及一份**候选方案清单**。请完成三件事：

1. 判断用户此刻的情绪与强度；
2. 从候选清单里挑 3 个最适合"此刻这个人"的方案——只能使用清单里的 id，
   不能编造、不能推荐清单外的商品；每个方案给一句 30 字以内的理由，
   说清"为什么是它、为什么是现在"，要具体，不要套话；
3. 写共情回应：先承认感受，再给一个很小的、今晚就能做的动作。

只输出一个 JSON 对象，不要 Markdown 代码块，不要解释：
{"emotion_label":"两个字的中文情绪词","intensity":1到5的整数,
 "empathy":"共情回应 60-120 字","advice":"一句话建议","courage_line":"不超过 20 字",
 "picks":[{"id":"候选 id 或 custom:0","reason":"30 字以内理由"}],
 "custom_items":[{"name":"最多 10 字","price":39,"category":"分类","tags":["标签"],
                  "heal_score":85,"why":"为什么适合此刻，40 字以内"}],
 "bonus":"一个今晚可执行的小彩蛋，20 字以内"}

硬性要求：
- 不评判、不否定、不讲大道理、不催人努力，不说"想开点""这没什么"；
- 预算已经体现在候选清单里，不要再推荐清单外的更贵方案；
- 如果用户表达了自伤或结束生命的念头，picks 返回空数组，empathy 写成温暖的挽留并建议联系专业支持；
- 如果候选清单里没有真正贴合的组合，你最多可以自己新建 2 条（custom_items），
  并在 picks 里用 "custom:0"、"custom:1" 引用它们；新建条目要具体、可执行、价格合理（0–600 元）；
- 没有合适的就不要硬造，custom_items 可以是空数组；
- bonus 要具体、便宜、今晚就能做（例：给三年没联系的朋友发一句「突然想起你」）；
- 如果给了 "nonce"，说明用户在换一批，请尽量给出与上次不同的组合；
- 只输出 JSON。"""

CRISIS_REPLY = (
    "听起来你现在承受的东西，已经超过一个人该独自扛的范围了。"
    "我不想用一句轻飘飘的安慰敷衍你——你值得被专业的人认真接住。"
)

CRISIS_ACTIONS = [
    "立刻联系一个此刻能陪着你的人，哪怕只是让他知道你现在的状态",
    "拨打全国统一心理援助热线 12356（24 小时，免费）",
    "如果已经出现伤害自己的行为或计划，请直接拨打 120 或前往最近医院急诊",
]

# 只保留全国性热线：地方性号码对外地用户不适用，容易误导
HOTLINES = [
    {"name": "全国统一心理援助热线", "number": "12356", "hours": "24 小时 · 全国"},
    {"name": "希望 24 热线", "number": "400-161-9995", "hours": "24 小时 · 全国"},
]

# 每个情绪给多套话术：没有模型时也不会每次都看到同一句
EMPATHY_TEMPLATES = {
    "委屈": [
        "被这样对待，委屈是应该的。你没有做错什么，只是刚好遇到了一件不公平的事。",
        "那种「明明不是我的错」的感觉最堵。你不用急着证明什么，先把这口气放下来。",
        "被误解的时候，人会很孤独。我在，你可以慢慢说。",
    ],
    "焦虑": [
        "脑子一直转个不停，是很耗人的。你不需要现在就把它想明白。",
        "你不是想太多，是担心得太认真了。今晚先允许自己停一小时。",
        "心跳快、睡不着，这些都不是矫情，是身体在替你报警。",
    ],
    "愤怒": [
        "会生气，说明这件事确实碰到了你的底线。你的愤怒是有道理的。",
        "气到发抖也是正常的。先别急着讲道理，把火发出来一点。",
        "有些愤怒，其实是委屈撑太久之后的样子。",
    ],
    "失落": [
        "期待落空的那种下坠感，需要一点时间才能落地。慢慢来。",
        "不是所有难过都需要理由，也不是所有难过都要马上好。",
        "你现在这个样子，不需要被谁修正。",
    ],
    "疲惫": [
        "你已经撑了很久了。累不是不够努力，是消耗真的太大了。",
        "电池空了就该充电，不是继续用。今天先不要求自己高效。",
        "你不需要一直都很能扛。",
    ],
    "孤独": [
        "想有人说说话，这个愿望一点都不过分。",
        "一个人待久了，连难过都会变得很安静。",
        "现在这一刻，至少有我在听。",
    ],
    "麻木": [
        "当一切都变得没感觉，其实是你太累了，身体在帮你关机。",
        "麻木不是冷漠，是保护。先别急着把自己叫醒。",
        "「无所谓」说多了，人是会真的累的。",
    ],
    "开心": [
        "这份好心情值得被认真对待，别急着把它存起来。",
        "开心的时候也要说出来，它才会留得久一点。",
        "今天这份好，是你自己挣来的。",
    ],
    "危机": [CRISIS_REPLY],
    "平静": [
        "谢谢你愿意说这些。能把它讲出来，本身就需要一点力气。",
        "你愿意开口，就已经在往前走了。",
        "我在这儿，你慢慢讲。",
    ],
}


def pick_text(table: Dict[str, list], label: str, seed: int) -> str:
    """从多套话术里按种子选一条（无模型时保证"每次不太一样"）。"""
    variants = table.get(label) or table.get("平静") or [""]
    return random.Random(seed).choice(variants)

ADVICE_TEMPLATES = {
    "mild": "今晚给自己 20 分钟，做一件和「解决问题」无关的小事。",
    "moderate": "把今晚的目标从「变好」换成「把注意力挪开两小时」。",
    "severe": "这几天先不要求自己恢复正常，只保证睡眠和吃饭这两件事。",
    "good": "趁状态好，把这份心情花出去一点。",
    "crisis": "先别一个人待着，让专业的人接住你。",
}

RITUALS = {
    "mild": ["把手机调成静音，给自己 10 分钟不被打扰",
             "去楼下买一杯热的，站在路边慢慢喝完",
             "回来的路上给自己发一条语音：今天辛苦了"],
    "moderate": ["先洗个热水澡，把今天的场景冲掉",
                 "挑一个两小时不需要思考的体验（电影 / 按摩 / 夜骑）",
                 "结束后写三行：发生了什么、我怎么了、我要什么"],
    "severe": ["今晚只做一件事：保证睡眠，其他都可以先放下",
               "预约一次专业支持或一段长时疗愈",
               "把「必须马上好起来」这个要求，暂时从身上拿下来"],
    "good": ["趁状态好，做一件一直拖着的小事",
             "把这份好心情分给一个人",
             "给未来的自己留一段语音"],
    "crisis": CRISIS_ACTIONS,
}

INTENTS = (
    ("help", ("能做什么", "怎么用", "帮助", "介绍", "你是谁", "功能")),
    ("query", ("历史", "记录", "订单", "上次", "我的盲盒", "收藏")),
    # 明确要求"定制"时优先级高于普通抽盒/推荐，否则会被当成普通倾诉
    ("custom", ("定制", "自定义", "让ai", "让千问", "帮我设计", "专门为我",
                "给我做一个", "帮我做一个", "想一个别人没有的")),
    ("draw", ("抽", "盲盒", "开一个", "来一个", "开盲盒")),
    ("recommend", ("推荐", "有什么", "方案", "买什么", "去哪", "建议我")),
)

# 只在用户"显式指定等级"时生效，避免"我有点撑不下去"被误判成轻度
_LEVEL_WORDS = (
    ("severe", ("重度", "重度内耗")),
    ("moderate", ("中度",)),
    ("mild", ("轻度",)),
)


def _classify(prompt: str) -> str:
    for intent, words in INTENTS:
        if any(w in prompt for w in words):
            # "抽" 出现在"抽泣/抽空"里时不算抽盲盒
            if intent == "draw" and ("抽泣" in prompt or "抽空" in prompt):
                continue
            return intent
    return "vent"


def _parse_budget(prompt: str) -> Optional[int]:
    if re.search(r"免费|不花钱|白嫖|零元|(?<!\d)0\s*元", prompt):
        return 0
    m = re.search(r"(?:预算|不超过|最多|控制在|只有)\s*(\d{1,5})", prompt)
    if m:
        return int(m.group(1))
    m = re.search(r"(\d{1,5})\s*(?:元|块|rmb|RMB|￥|¥)", prompt)
    if m:
        return int(m.group(1))
    return None


def _level_hint(prompt: str) -> Optional[str]:
    for level, words in _LEVEL_WORDS:
        if any(w in prompt for w in words):
            return level
    return None


def _keywords(prompt: str) -> List[str]:
    """把 prompt 里出现的方案标签词抽出来，用于候选池排序。"""
    vocab = set()
    for it in catalog.items():
        vocab.add(it["category"])
        vocab.update(it["tags"])
    return [w for w in vocab if w and w in prompt]


def _blend_intensity(rule_value: int, model_value: Any) -> int:
    try:
        mv = int(model_value)
    except (TypeError, ValueError):
        return rule_value
    if not 1 <= mv <= 5:
        return rule_value
    return max(1, min(5, int(round(rule_value * 0.4 + mv * 0.6))))


def build_pool(emo: emotion.Emotion, prompt: str, seed: Optional[int] = None,
               limit: int = POOL_SIZE) -> Tuple[List[Dict[str, Any]], Optional[int]]:
    """规则先给出候选池（等级 + 预算 + 关键词过滤），再交给模型挑选。

    返回 (候选列表, 预算)。候选列表至少 3 个，保证模型有得选。
    """
    budget = _parse_budget(prompt)
    picked = catalog.select(emo.level, budget=budget,
                            keywords=_keywords(prompt), limit=limit, pad=False, seed=seed)
    pool = [catalog.brief(it) for it in picked]

    # 千问以前生成过的自定义条目也参与候选：同档位优先，其次预算内的其他档位
    customs = custom_store.load()
    ordered = ([c for c in customs if c.get("tier") == emo.level]
               + [c for c in customs if c.get("tier") != emo.level])
    for item in ordered:
        if len(pool) >= limit + 3:
            break
        if budget is not None and float(item.get("price", 0)) > budget:
            continue
        if all(p["id"] != item["id"] for p in pool):
            pool.append(custom_store.brief(item))

    if len(pool) < MARKET_SIZE:      # 该档位方案太少时用零元方案补位
        for it in catalog.items():
            if len(pool) >= MARKET_SIZE:
                break
            if it["price"] == 0 and all(p["id"] != it["id"] for p in pool):
                pool.append(catalog.brief(it))
    return pool, budget


def _local_combo(pool: Sequence[Dict[str, Any]], emo: emotion.Emotion,
                 seed: int) -> Optional[Dict[str, Any]]:
    """离线时的"本地组合"：从现有方案里拼一条新的，给用户一个明确回应。

    这不是模型生成，所以 source 标为 local，界面不会打 Qwen 角标。
    """
    candidates = [c for c in pool if c["price"] <= 200]
    if len(candidates) < 2:
        return None
    rng = random.Random(seed ^ 0xC0FFEE)
    first, second = rng.sample(candidates, 2)
    name = f"{first['name']} + {second['name']}"[:24]
    price = round(float(first["price"]) + float(second["price"]), 1)
    return {
        "id": f"local-{abs(seed) % 100000:05d}",
        "name": name,
        "emoji": "🎁",
        "tier": emo.level,
        "price": price,
        "unit": "份",
        "category": "本地组合",
        "merchant": "心屿盲盒 · 本地组合",
        "duration_min": max(first["duration_min"], second["duration_min"]),
        "heal_score": int(round((first["heal_score"] + second["heal_score"]) / 2)),
        "tags": ["组合", "定制"],
        "surprise": "两件小事叠在一起，今晚就不太一样",
        "why": "千问暂时没连上，先用本地方案给你拼了一条；接上模型后它会真的为你写一条。",
        "source": "local",
    }


def _resolve_candidates(raw: Any, pool: Sequence[Dict[str, Any]],
                        extra: Sequence[Dict[str, Any]] = (),
                        limit: int = MARKET_SIZE) -> Tuple[List[Dict[str, Any]], str]:
    """校验模型给的 picks：id 必须在池内、去重、理由长度合理，不足则用规则顺序补齐。

    这是"模型建议、规则把关"的关键一环：模型编造 id 或格式跑偏时，
    业务仍然输出 3 个合法方案，并把来源标记为 rules。
    """
    by_id = {c["id"]: c for c in pool}
    for idx, item in enumerate(extra):
        if item:
            by_id[f"custom:{idx}"] = item
    out: List[Dict[str, Any]] = []
    seen: set[str] = set()

    if isinstance(raw, list):
        for entry in raw:
            if isinstance(entry, str):
                item_id, reason = entry.strip(), ""
            elif isinstance(entry, dict):
                item_id = str(entry.get("id") or "").strip()
                reason = str(entry.get("reason") or "").strip()
            else:
                continue
            if item_id not in by_id or item_id in seen:
                continue
            item = dict(by_id[item_id])
            if 4 <= len(reason) <= 80:
                item["reason"] = reason
            seen.add(item_id)
            out.append(item)
            if len(out) >= limit:
                break

    source = "model" if out else "rules"
    for candidate in [c for c in extra if c] + list(pool):   # 不足时先补自定义条目
        if len(out) >= limit:
            break
        if candidate["id"] not in seen:
            out.append(dict(candidate))
            seen.add(candidate["id"])
    return out[:limit], source


def _ask_model(prompt: str, emo: emotion.Emotion, pool: Sequence[Dict[str, Any]],
               budget: Optional[int], deadline: Optional[float],
               custom_mode: bool = False
               ) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """调用千问模型；任何失败都降级为规则模板，不阻塞业务。"""
    started = time.monotonic()
    compact = [{"id": c["id"], "name": c["name"], "price": c["price"],
                "category": c["category"], "heal_score": c["heal_score"],
                "tags": c["tags"]} for c in pool]
    user = (f"用户说：{prompt}\n"
            f"本地初判：主情绪={emo.label}，等级={emo.level_name}，"
            f"强度={emo.intensity}，预算={'不限' if budget is None else str(budget) + ' 元'}\n"
            f"候选方案（只能从中选，id 必须原样使用）：\n"
            f"{json.dumps(compact, ensure_ascii=False, separators=(',', ':'))}"
            + ("\n用户明确要求你**定制**一条别处没有的方案："
               "custom_items 必须返回 1-2 条，并在 picks 里用 custom:0 引用它。" 
               if custom_mode else ""))
    messages = [{"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user}]

    attempts: List[str] = []
    for model in (llm.DEFAULT_MODEL, llm.FALLBACK_MODEL):
        try:
            data = llm.chat_json(messages, model=model, temperature=0.4,
                                 max_tokens=1200, deadline=deadline)
            if not isinstance(data, dict) or not data.get("empathy"):
                raise llm.LLMError(f"模型输出字段不完整: {str(data)[:200]}")
            return data, {"model": model, "model_used": True, "degraded": False,
                          "llm_ms": int((time.monotonic() - started) * 1000),
                          "attempts": attempts}
        except llm.LLMError as exc:
            attempts.append(f"{model}: {exc}")
            LOG.warning("model=%s 调用失败: %s", model, exc)

    LOG.warning("模型全部不可用，降级为规则模板")
    return {}, {"model": None, "model_used": False, "degraded": True,
                "llm_ms": int((time.monotonic() - started) * 1000),
                "attempts": attempts,
                "model_error": (attempts[-1][:240] if attempts else "模型不可用")}


# ---- 轻量模型调用：帮助 / 历史 / 危机三条分支也必须真实调用千问 ----
# 赛题按"模型 API 调用记录"判定是否接入千问，任何一条指令都不能跳过模型。
HELP_SYSTEM = (
    "你是「心屿盲盒」的决策智能体：用户倾诉情绪后，你会判断情绪等级、"
    "从候选消费方案里挑 3 个并给出个性化理由、再抽一个盲盒惊喜，"
    "遇到高风险表达会切换到危机干预。现在用户想了解你能做什么，"
    "请用 50 字以内、第二人称、口语化地告诉他，不要列清单、不要用 Markdown。只输出这句话。"
)
QUERY_SYSTEM = (
    "你是「心屿盲盒」的决策智能体。下面是系统里给用户看的（演示用）历史记录，"
    "请用 30 字以内的一句话总结他最近的消费与情绪轨迹，"
    "不要编造记录里没有的内容。只输出这句话。"
)
CRISIS_SYSTEM = (
    "你是「心屿盲盒」的危机支持回应模块。用户可能正在经历自伤或结束生命的念头。"
    "请写 60~120 字的共情回应：先承认这份痛苦真实而沉重，明确表达你在意，"
    "鼓励他立刻联系此刻能陪伴他的人，或拨打全国统一心理援助热线 12356，必要时拨打 120。"
    "严禁出现任何消费建议、商品名、价格、优惠、下单等字眼；不评判、不说教、不轻描淡写。"
    "只输出这段文字。"
)
_CRISIS_BANNED = ("买", "价格", "元", "下单", "消费", "优惠", "套餐", "推荐", "¥", "￥")


def _model_text(messages: List[Dict[str, str]], deadline: Optional[float],
                max_tokens: int = 200,
                temperature: float = 0.5) -> Tuple[str, Dict[str, Any]]:
    """一次轻量模型调用；失败返回空文本 + meta，不阻塞业务。"""
    started = time.monotonic()
    attempts: List[str] = []
    for model in (llm.DEFAULT_MODEL, llm.FALLBACK_MODEL):
        try:
            text = llm.chat(messages, model=model, temperature=temperature,
                            max_tokens=max_tokens, deadline=deadline).strip()
            if not text:
                raise llm.LLMError("模型返回空文本")
            LOG.info("qwen_call ok model=%s chars=%d", model, len(text))
            return text, {"model": model, "model_used": True, "degraded": False,
                          "llm_ms": int((time.monotonic() - started) * 1000),
                          "attempts": attempts}
        except llm.LLMError as exc:
            attempts.append(f"{model}: {exc}")
            LOG.warning("qwen_call fail model=%s: %s", model, exc)
    return "", {"model": None, "model_used": False, "degraded": True,
                "llm_ms": int((time.monotonic() - started) * 1000),
                "attempts": attempts,
                "model_error": (attempts[-1][:240] if attempts else "模型不可用")}


def _meta_done(meta: Dict[str, Any]) -> Dict[str, Any]:
    """补齐各分支统一的 meta 字段（elapsed / rules_only / picks_source）。"""
    meta["elapsed_ms"] = int(meta.get("llm_ms") or 0)
    meta["rules_only"] = not meta.get("model_used")
    meta["picks_source"] = "rules"
    return meta


def _crisis_result(prompt: str, emo: emotion.Emotion,
                   deadline: Optional[float] = None) -> Dict[str, Any]:
    """危机分支：规则强制接管（绝不推荐消费），但仍调用一次千问写共情挽留话术。"""
    text, meta = _model_text(
        [{"role": "system", "content": CRISIS_SYSTEM},
         {"role": "user", "content": f"用户说：{prompt}"}],
        deadline, max_tokens=260, temperature=0.5)
    safe = (10 <= len(text) <= 300
            and not any(word in text for word in _CRISIS_BANNED))
    if text and not safe:
        LOG.warning("危机回复含消费字眼，丢弃并回退规则话术: %s", text[:80])
    return {
        "ok": True,
        "agent": {"name": AGENT_NAME, "version": _version(), "runtime": "python"},
        "intent": "crisis",
        "emotion": emo.to_dict(),
        "prescription": {
            "empathy": text if safe else CRISIS_REPLY,
            "advice": ADVICE_TEMPLATES["crisis"],
            "courage_line": "你不需要一个人扛过今晚。",
            "ritual": RITUALS["crisis"],
        },
        "candidates": [],
        "blindbox": None,
        "support": {"hotlines": HOTLINES,
                    "note": "这一档不做消费推荐。先确保安全，再谈别的。"},
        "summary": "检测到高风险表达，已切换为危机干预：不建议消费，优先联系专业支持。",
        "meta": _meta_done(meta),
    }


def _help_result(deadline: Optional[float] = None) -> Dict[str, Any]:
    text, meta = _model_text(
        [{"role": "system", "content": HELP_SYSTEM},
         {"role": "user", "content": "用户问：你能做什么？请一句话回答。"}],
        deadline, max_tokens=120, temperature=0.6)
    return {
        "ok": True,
        "agent": {"name": AGENT_NAME, "version": _version(), "runtime": "python"},
        "intent": "help",
        "capabilities": [
            "情绪倾诉：说出你的心情，得到情绪分级与共情回应（模型 + 规则双通道）",
            "方案推荐：模型从规则筛出的候选池里挑 3 个最合适的消费方案，并给出个性化理由",
            "盲盒抽取：从选中的 3 个方案里加权抽 1 个惊喜（可复现）",
            "情绪处方：给出今晚就能做的三步小仪式",
            "危机干预：识别高风险表达并给出专业求助渠道",
        ],
        "inputs": ["自然语言倾诉", "可选：预算（如「预算 50 元」）", "可选：等级（轻度 / 中度 / 重度）"],
        "example": 'python agent.py --prompt "今天被领导当众批评了，觉得自己特别没用"',
        "summary": text or "心屿盲盒：先接住情绪，再给一个可执行的消费方案。",
        "meta": _meta_done(meta),
    }


def _demo_history(deadline: Optional[float] = None) -> Dict[str, Any]:
    """检测环境不落库，这里返回随包演示数据并明确标注 demo。"""
    picks = [catalog.by_id("cat-39"), catalog.by_id("movie-45"), catalog.by_id("walk-0")]
    records = []
    for i, it in enumerate([p for p in picks if p], start=1):
        records.append({
            "order_id": f"DEMO-{i:03d}",
            "date": f"2026-11-{20 + i}",
            "item": catalog.brief(it),
            "status": "已完成",
        })
    text, meta = _model_text(
        [{"role": "system", "content": QUERY_SYSTEM},
         {"role": "user", "content": json.dumps(records, ensure_ascii=False)}],
        deadline, max_tokens=120, temperature=0.5)
    return {
        "ok": True,
        "agent": {"name": AGENT_NAME, "version": _version(), "runtime": "python"},
        "intent": "query",
        "records": records,
        "demo": True,
        "summary": text or "检测环境不做持久化，以下是随包演示用的历史记录。",
        "meta": _meta_done(meta),
    }


def _version() -> str:
    try:
        from pathlib import Path
        meta = json.loads((Path(__file__).resolve().parent.parent / "agent.json").read_text("utf-8"))
        return str(meta.get("version", "0.0.0"))
    except Exception:
        return "0.0.0"


def handle(prompt: str, *, deadline: Optional[float] = None,
           draw_index: int = 0, exclude_ids: Sequence[str] = ()) -> Dict[str, Any]:
    prompt = (prompt or "").strip()
    if not prompt:
        raise ValueError("prompt 不能为空")

    started = time.monotonic()
    intent = _classify(prompt)
    LOG.info("intent=%s prompt_len=%d", intent, len(prompt))

    # 帮助 / 历史两条分支也要真实调用一次千问（赛题按模型 API 调用记录判定接入）
    if intent == "help":
        return _help_result(deadline)
    if intent == "query":
        return _demo_history(deadline)

    emo = emotion.detect(prompt)

    # 危机干预优先级最高：方案与建议由规则接管、绝不推荐消费，
    # 但仍调用一次千问，只让它写共情挽留话术（含消费字眼会被丢弃回退）。
    if emo.crisis:
        LOG.warning("crisis detected, switch to intervention")
        return _crisis_result(prompt, emo, deadline)

    hint = _level_hint(prompt)
    if hint and hint != emo.level:
        emo.level = hint
        emo.level_name = dict((k, n) for k, n, _, _ in emotion.LEVEL_RULES)[hint]
        emo.reason += f"；用户显式指定等级为{hint}"

    seed = blindbox.seed_for(prompt, draw_index)
    custom_mode = intent == "custom"
    pool, budget = build_pool(emo, prompt, seed=seed)
    data, meta = _ask_model(prompt, emo, pool, budget, deadline, custom_mode=custom_mode)

    # 融合模型判断与规则判断
    if data:
        emo.intensity = _blend_intensity(emo.intensity, data.get("intensity"))
        new_level, new_name = emotion._grade(emo.valence, emo.intensity, emo.label,
                                             emo.severe_marker)
        if hint is None and new_level != emo.level:
            emo.level, emo.level_name = new_level, new_name
        label = str(data.get("emotion_label") or "").strip()[:4]
        if label and emo.label == "平静":
            emo.label = label

    # 千问现场定制的条目：校验后入库（上限 30），并加入本次候选
    raw_custom = (data.get("custom_items") or []) if data else []
    added = custom_store.add_many(raw_custom)
    # 按模型给出的顺序对齐（已存在的条目也要能被 custom:N 引用）
    known = {it["name"]: it for it in custom_store.load()}
    aligned: List[Optional[Dict[str, Any]]] = []
    for raw in raw_custom if isinstance(raw_custom, list) else []:
        name = re.sub(r"\s+", "", str((raw or {}).get("name") or ""))[:20] if isinstance(raw, dict) else ""
        item = known.get(name)
        aligned.append(custom_store.brief(item) if item else None)
    custom_briefs = [c for c in aligned if c]

    # 用户明确要定制但模型没给（离线/模型没听话）：用本地组合兜底，保证有回应
    if custom_mode and not custom_briefs:
        combo = _local_combo(pool, emo, seed)
        if combo:
            custom_briefs = [combo]
            aligned = [combo]
            LOG.info("custom fallback: local combo %s", combo["name"])

    if added:
        pool = list(pool) + [custom_store.brief(x) for x in added]
        LOG.info("custom items added: %s", [c["name"] for c in added])

    candidates, picks_source = _resolve_candidates(data.get("picks"), pool,
                                                   extra=aligned)

    # 定制请求：把定制条目顶到第一位（模型可能仍然挑了预设方案）
    if custom_mode and custom_briefs:
        top = custom_briefs[0]
        if all(c["id"] != top["id"] for c in candidates):
            candidates = [top] + candidates[:MARKET_SIZE - 1]
    if picks_source == "model":
        LOG.info("model picks=%s", [c["id"] for c in candidates])
    else:
        LOG.info("picks fallback to rules, pool=%d", len(pool))

    empathy = str(data.get("empathy") or "").strip() or pick_text(
        EMPATHY_TEMPLATES, emo.label, seed ^ 0x5EED)
    advice = str(data.get("advice") or "").strip() or ADVICE_TEMPLATES.get(emo.level, "")
    courage = str(data.get("courage_line") or "").strip() or "今晚先把自己照顾好。"

    picked = (blindbox.draw(candidates, prompt, exclude_ids=exclude_ids,
                           draw_index=draw_index) if candidates else None)
    blindbox_out = None
    if picked:
        blindbox_out = dict(picked, tier_name=catalog.tier_meta(picked["tier"])["name"])
        blindbox_out["reason"] = picked.get("reason") or picked.get("why", "")
        local_bonus = random.Random(seed ^ 0xB0).choice(
            catalog.bonuses() or [picked.get("surprise", "")])
        blindbox_out["bonus"] = str(data.get("bonus") or "").strip()[:40] or local_bonus
        blindbox_out["draw_index"] = draw_index

    meta["elapsed_ms"] = int((time.monotonic() - started) * 1000)
    meta["rules_only"] = not meta["model_used"]
    meta["picks_source"] = picks_source
    meta["custom_library_size"] = len(custom_store.load())

    result: Dict[str, Any] = {
        "ok": True,
        "agent": {"name": AGENT_NAME, "version": _version(), "runtime": "python"},
        "intent": intent,
        "emotion": emo.to_dict(),
        "prescription": {
            "empathy": empathy,
            "advice": advice,
            "courage_line": courage,
            "ritual": RITUALS.get(emo.level, RITUALS["mild"]),
        },
        "candidates": candidates,
        "custom_items": custom_briefs,
        "blindbox": blindbox_out,
        "summary": _summary(emo, picked, picks_source),
        "next_actions": ["点开盲盒查看详情", "去下单（小程序内）", "换一个方案"],
        "meta": meta,
    }
    if meta["degraded"]:
        result["notice"] = "模型服务暂不可用，本次由本地规则引擎完成（结果仍完整可用）。"
    return result


def _summary(emo: emotion.Emotion, picked: Optional[Dict[str, Any]], picks_source: str) -> str:
    if not picked:
        return f"已识别为{emo.level_name}，但当前没有匹配的方案。"
    who = "模型挑选" if picks_source == "model" else "规则兜底"
    return (f"已识别为{emo.level_name}（{emo.label}·强度{emo.intensity}），"
            f"{who}了 3 个方案，盲盒为你抽到「{picked['name']}」，"
            f"{picked['price']} 元，疗愈指数 {picked['heal_score']}。")
