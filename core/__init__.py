"""检测入口的核心业务包：情绪引擎、选品、盲盒编排。

模块划分：
- emotion   纯规则情绪识别与分级（无网络、可复现）
- catalog   本地方案库加载与筛选
- blindbox  盲盒抽取（加权随机 + 可复现种子）
- llm       千问模型客户端（仅标准库）
- business  把以上模块编排成一次完整业务处理
"""

__all__ = ["emotion", "catalog", "blindbox", "llm", "business"]
