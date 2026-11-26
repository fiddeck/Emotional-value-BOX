"""情绪识别与分级：纯规则实现，不依赖网络与模型。

设计原则
1. 检测入口必须"即使模型不可用也能给出业务结果"，因此情绪识别先由本地词典给出
   可复现的基线结论，再让模型做语义增强（改写共情话术、修正标签）。
2. 危机（自伤/自杀）识别永远走规则且优先级最高，绝不交给模型决定。
3. 所有阈值集中在 LEVEL_RULES 中，方便调参。
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Tuple

# ---------------------------------------------------------------- 词表

# 标签 -> (效价 valence, 唤醒 arousal, 关键词)
# valence: -1 极负面 ~ +1 极正面；arousal: 0 平静 ~ 1 激动
FAMILIES: Dict[str, Tuple[float, float, Tuple[str, ...]]] = {
    "委屈": (-0.65, 0.40, (
        "委屈", "不被理解", "没人懂", "被误解", "挨批", "被骂", "批评", "冤枉",
        "背锅", "被否定", "白干", "凭什么", "不公平", "哭",
    )),
    "焦虑": (-0.55, 0.75, (
        "焦虑", "紧张", "慌", "压力大", "压力", "睡不着", "失眠", "担心",
        "内耗", "纠结", "反复想", "心慌", "来不及", "deadline", "ddl", "怕",
    )),
    "愤怒": (-0.75, 0.85, (
        "生气", "愤怒", "气死", "火大", "烦死", "破防", "想骂人",
        "离谱", "忍不了", "炸了", "无语",
    )),
    "失落": (-0.60, 0.30, (
        "失落", "失望", "难过", "伤心", "沮丧", "emo", "低落", "没劲",
        "遗憾", "失败", "搞砸", "分手", "失恋", "被拒", "郁闷", "难受",
        "心塞", "憋屈", "丧", "想哭",   
    )),
    "无助": (-0.60, 0.30, (
        "无助", "迷茫", "看不到希望", "没方向", "不知道怎么办", "不知所措",
        "撑不下去",
    )),
    "烦躁": (-0.45, 0.55, (
        "烦", "烦躁", "心里堵", "堵得慌", "闷", "坐不住", "静不下来",
        "看什么都不顺眼",
    )),
    "疲惫": (-0.40, 0.20, (
        "累", "疲惫", "没力气", "心累", "透支", "耗尽", "加班", "熬夜",
        "撑不住", "卷不动", "躺平", "干涸", "崩溃",
    )),
    "孤独": (-0.55, 0.25, (
        "孤独", "寂寞", "一个人", "没人陪", "没朋友", "空落落", "想找人说话",
        "没人说话", "异乡", "漂泊",
    )),
    "麻木": (-0.30, 0.15, (
        "麻木", "没意思", "无感", "摆烂", "空", "没意义", "机械", "行尸走肉",
    )),
    "开心": (0.65, 0.55, (
        "开心", "高兴", "快乐", "顺利", "升职", "加薪", "通过", "上岸",
        "被夸", "惊喜", "幸福", "有奔头", "买车", "买房", "恋爱", "结婚", "生娃", "毕业", "顺心", "成功"
    )),
}

# 否定前缀：把正面/负面翻转（"不开心" -> 失落）
NEGATED = {
    "不开心": "失落", "不高兴": "失落", "不快乐": "失落", "笑不出来": "失落",
    "不顺利": "失落", "没意思": "麻木", "不想上班": "疲惫",
}

# 危机信号：必须最先命中，且一旦命中不再推荐消费
CRISIS_WORDS = (
    "不想活", "不想活了", "自杀", "轻生", "结束生命", "活不下去", "活着没意思",
    "活着没意义", "自残", "割腕", "跳楼", "伤害自己", "了断", "遗书","自我切割", "自我伤害", "自我了断", "自我了结", "自我结束", "自我终结",
    "自我毁灭", "自我消亡", "死了算了", "想死", "切腹自尽" ,"去死", "死了就好", "死了就行", "死了", "od", "overdose","切手", "割手")

# 强度修饰词
INTENSIFIERS = ("特别", "非常", "极其", "超级", "巨", "贼", "太", "爆", "真的",
                "好", "很", "巨他妈", "他妈的", "特么", "tmd", "tm", "他妈", "无敌")

# 长期性词：说明不是一时情绪，强度上调（"最近""每天"往往比感叹号更能说明问题）
CHRONIC = ("每天", "最近", "一直", "好几", "三天", "一周", "反复", "总是",
           "已经", "很久", "持续")

# 弱化词：说明当事人自己也在往下调（"有点烦"不该被当成"非常痛苦"）
SOFTENERS = ("有点", "稍微", "一点点", "还好", "有些")

# 高危但不构成危机：必须给出重度方案，不能被一句"有点"降级
SEVERE_MARKERS = ("崩溃", "撑不住", "撑不下去", "熬不住", "扛不住", "顶不住")

# 分级阈值：按 (level, 名称, 建议价格带, 说明)
LEVEL_RULES = (
    ("crisis", "危机状态", (0, 0), "不给消费建议，先给专业支持"),
    ("severe", "重度内耗", (128, 600), "需要一段结构化的疗愈体验"),
    ("moderate", "中度低落", (39, 128), "需要一次把注意力挪开的体验"),
    ("mild", "轻度郁闷", (0, 39), "一点小确幸就够"),
    ("good", "状态不错", (0, 60), "给好心情一个奖励"),
)

_CRISIS_RE = re.compile("|".join(re.escape(w) for w in CRISIS_WORDS))


@dataclass
class Emotion:
    label: str = "平静"
    valence: float = 0.0
    arousal: float = 0.2
    intensity: int = 2                 # 1~5
    level: str = "mild"
    level_name: str = "轻度郁闷"
    crisis: bool = False
    severe_marker: bool = False
    matches: List[str] = field(default_factory=list)
    reason: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


def _hit_score(text: str, words: Tuple[str, ...]) -> Tuple[int, List[str]]:
    hits = [w for w in words if w in text]
    return len(hits), hits


def detect(text: str) -> Emotion:
    """从自然语言里识别情绪，返回可复现的基线结论。"""
    t = (text or "").strip()
    low = t.lower()

    # 1) 危机优先
    if _CRISIS_RE.search(t):
        return Emotion(label="危机", valence=-0.95, arousal=0.6, intensity=5,
                       level="crisis", level_name="危机状态", crisis=True,
                       matches=[m.group(0) for m in _CRISIS_RE.finditer(t)],
                       reason="命中自伤/自杀风险词，触发危机干预分支")

    # 2) 否定短语先翻转，避免"不开心"被算成"开心"
    flip: List[str] = []
    for phrase, family in NEGATED.items():
        if phrase in t:
            flip.append(family)
    for phrase, family in NEGATED.items():
        t = t.replace(phrase, " " + family + " ")

    # 3) 各情绪族打分
    scored: List[Tuple[float, str, List[str]]] = []
    for family, (val, aro, words) in FAMILIES.items():
        n, hits = _hit_score(t, words)
        if n:
            scored.append((n + (0.8 if family in flip else 0.0), family, hits))
    scored.sort(key=lambda x: x[0], reverse=True)

    if not scored:
        return Emotion(label="平静", valence=-0.1, arousal=0.2, intensity=1,
                       level="mild", level_name="轻度郁闷",
                       reason="未命中情绪词，按轻度郁闷处理并邀请用户多说一点")

    top_score, label, hits = scored[0]
    val, aro, _ = FAMILIES[label]

    # 4) 强度：基础 2 + 修饰词 + 标点/感叹 + 多族共现
    intensity = 2
    if any(w in low for w in INTENSIFIERS):
        intensity += 1
    if re.search(r"[!！]{2,}|[?？]{2,}|[。.]{3,}", t) or "啊啊" in t:
        intensity += 1
    if len(scored) >= 3:
        intensity += 1
    if top_score >= 3:
        intensity += 1
    if any(w in t for w in CHRONIC):
        intensity += 1
    if any(w in t for w in SOFTENERS):
        intensity -= 1
    if any(w in t for w in SEVERE_MARKERS):
        intensity = max(intensity, 4)
    intensity = max(1, min(5, intensity))

    # 5) 效价：按命中族数加权平均（避免单一词过拟合）
    total = sum(s for s, _, _ in scored)
    valence = sum(FAMILIES[f][0] * s for s, f, _ in scored) / total
    arousal = sum(FAMILIES[f][1] * s for s, f, _ in scored) / total

    severe_flag = any(w in t for w in SEVERE_MARKERS)
    level, level_name = _grade(valence, intensity, label, severe_flag)
    reason = f"命中「{'、'.join(hits[:5])}」等 {int(top_score) or 1} 个情绪词，主情绪为{label}"

    return Emotion(label=label, valence=round(valence, 2), arousal=round(arousal, 2),
                   intensity=intensity, level=level, level_name=level_name,
                   crisis=False, severe_marker=severe_flag,
                   matches=hits[:8], reason=reason)


def _grade(valence: float, intensity: int, label: str,
           severe_flag: bool = False) -> Tuple[str, str]:
    if label == "开心" and valence > 0.35:
        return "good", "状态不错"
    # "崩溃/撑不住/熬不住"本身就是重度信号，不该因为措辞平淡被判成中度
    if severe_flag or intensity >= 5 or valence <= -0.72:
        return "severe", "重度内耗"
    if intensity >= 3 or valence <= -0.5:
        return "moderate", "中度低落"
    return "mild", "轻度郁闷"


def level_price_band(level: str) -> Tuple[int, int]:
    for key, _, band, _ in LEVEL_RULES:
        if key == level:
            return band
    return (0, 60)
