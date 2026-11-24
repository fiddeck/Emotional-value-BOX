"""千问模型客户端：仅使用标准库（urllib），零第三方依赖。

约束落地
- API Key / BaseURL 一律来自环境变量，不接受硬编码；
- 仅允许赛题白名单模型；
- 只调用 Chat Completions（OpenAI 兼容 / DashScope 原生），不用 Responses API、
  不用内置工具、不上传文件；
- 对限流、超时、5xx 做指数退避 + 抖动重试，并遵守 Retry-After；
- 端点候选自动降级：OpenAI 兼容端点 404 时自动尝试 DashScope 原生端点。
"""
from __future__ import annotations

import json
import logging
import os
import random
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

LOG = logging.getLogger("agent.llm")

ALLOWED_MODELS = (
    "deepseek-v4-flash", "deepseek-v4-flash-0731", "deepseek-v4-pro",
    "qwen3-tts-flash", "qwen3.6-flash", "qwen3.6-plus",
    "qwen3.7-max", "qwen3.7-plus", "qwen3.8-max",
)
DEFAULT_MODEL = "qwen3.6-flash"
FALLBACK_MODEL = "qwen3.6-plus"

_RETRY_HTTP = {408, 409, 425, 429, 500, 502, 503, 504}
_RETRY_HINTS = ("throttling", "requestlimit", "limitrequests", "rate limit",
                "ratelimit", "too many requests", "flow control", "quota",
                "allocated", "overload", "busy", "timeout")

# 进程内记录已确认不存在的端点，避免每次都白跑一次 404
_DEAD_ENDPOINTS: set[str] = set()


class LLMError(RuntimeError):
    """模型调用失败（重试耗尽或不可重试）。"""


def endpoint_candidates() -> List[Tuple[str, str]]:
    """按优先级返回 [(url, style)]，全部来自环境变量。"""
    out: List[Tuple[str, str]] = []
    openai_base = (os.environ.get("OPENAI_BASE_URL") or "").strip().rstrip("/")
    if openai_base:
        out.append((f"{openai_base}/chat/completions", "openai"))
    dash_base = (os.environ.get("DASHSCOPE_BASE_URL") or "").strip().rstrip("/")
    if dash_base:
        out.append((f"{dash_base}/chat/completions", "openai"))
        out.append((f"{dash_base}/services/aigc/text-generation/generation", "dashscope"))
    return out


def _api_key() -> str:
    key = (os.environ.get("DASHSCOPE_API_KEY") or "").strip()
    if not key:
        raise LLMError("缺少 DASHSCOPE_API_KEY 环境变量")
    return key


def _payload(style: str, model: str, messages: List[Dict[str, str]],
             temperature: float, max_tokens: int) -> Dict[str, Any]:
    if style == "openai":
        return {"model": model, "messages": messages, "stream": False,
                "temperature": temperature, "max_tokens": max_tokens}
    return {"model": model,
            "input": {"messages": messages},
            "parameters": {"result_format": "message",
                           "temperature": temperature,
                           "max_tokens": max_tokens}}


def _extract(style: str, data: Dict[str, Any]) -> str:
    try:
        if style == "openai":
            return data["choices"][0]["message"]["content"] or ""
        out = data.get("output") or {}
        if "choices" in out:
            return out["choices"][0]["message"]["content"] or ""
        return out.get("text") or ""
    except (KeyError, IndexError, TypeError, AttributeError) as exc:
        raise LLMError(f"无法解析模型响应: {str(data)[:400]}") from exc


def _sleep_backoff(attempt: int, deadline: Optional[float], retry_after: Optional[float]) -> None:
    delay = retry_after if retry_after else min(2.0 ** attempt + random.uniform(0, 0.8), 20.0)
    if deadline is not None:
        delay = max(0.0, min(delay, deadline - time.monotonic()))
    LOG.info("backoff %.2fs", delay)
    time.sleep(delay)


def chat(messages: List[Dict[str, str]], *,
         model: str = DEFAULT_MODEL,
         temperature: float = 0.3,
         max_tokens: int = 1200,
         max_retries: int = 4,
         timeout: float = 60.0,
         deadline: Optional[float] = None) -> str:
    """调用 Chat API 返回纯文本；失败抛 LLMError。"""
    if model not in ALLOWED_MODELS:
        raise LLMError(f"模型 {model!r} 不在赛题允许列表内")

    candidates = [c for c in endpoint_candidates() if c[0] not in _DEAD_ENDPOINTS]
    if not candidates:
        raise LLMError("没有可用的模型端点（请检查 OPENAI_BASE_URL / DASHSCOPE_BASE_URL）")

    key = _api_key()
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {key}"}
    last_err = ""

    for url, style in candidates:
        body = json.dumps(_payload(style, model, messages, temperature, max_tokens),
                          ensure_ascii=False).encode("utf-8")
        for attempt in range(max_retries + 1):
            if deadline is not None and time.monotonic() >= deadline - 5:
                raise LLMError("接近整体执行时限，停止模型调用")

            req = urllib.request.Request(url, data=body, headers=headers, method="POST")
            try:
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    text = _extract(style, json.loads(resp.read().decode("utf-8")))
                LOG.info("model=%s style=%s attempt=%d ok chars=%d", model, style, attempt, len(text))
                return text

            except urllib.error.HTTPError as exc:
                raw = exc.read().decode("utf-8", "replace")[:600]
                last_err = f"HTTP {exc.code}: {raw}"
                if exc.code in (404, 405):
                    LOG.warning("endpoint %s 不可用(%s)，切换下一个候选", url, exc.code)
                    _DEAD_ENDPOINTS.add(url)
                    break
                retryable = (exc.code in _RETRY_HTTP
                             or any(h in raw.lower() for h in _RETRY_HINTS))
                LOG.warning("model=%s attempt=%d %s retryable=%s", model, attempt, last_err, retryable)
                if not retryable:
                    raise LLMError(last_err) from exc
                retry_after = None
                ra = exc.headers.get("Retry-After") if exc.headers else None
                if ra:
                    try:
                        retry_after = float(ra)
                    except ValueError:
                        retry_after = None
                if attempt >= max_retries:
                    break
                _sleep_backoff(attempt, deadline, retry_after)

            except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
                last_err = f"{type(exc).__name__}: {exc}"
                reason = getattr(exc, "reason", exc)
                # 连接被拒说明端点根本没起来：重试没有意义，直接换下一个候选端点
                if isinstance(reason, ConnectionRefusedError) or isinstance(exc, ConnectionRefusedError):
                    LOG.warning("endpoint %s 连接被拒，跳过", url)
                    _DEAD_ENDPOINTS.add(url)
                    break
                LOG.warning("model=%s attempt=%d %s (retryable)", model, attempt, last_err)
                if attempt >= max_retries:
                    break
                _sleep_backoff(attempt, deadline, None)

    raise LLMError(f"模型调用失败: {last_err}")


def chat_json(messages: List[Dict[str, str]], **kw) -> Dict[str, Any]:
    """健壮解析模型输出的 JSON（容忍代码块包裹与前后噪声）。"""
    text = chat(messages, **kw).strip()
    if text.startswith("```"):
        parts = text.split("```")
        text = parts[1] if len(parts) >= 2 else text
        text = text[4:].strip() if text.lower().startswith("json") else text.strip()
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        raise LLMError(f"模型未返回 JSON: {text[:200]}")
    try:
        return json.loads(text[start:end + 1])
    except json.JSONDecodeError as exc:
        raise LLMError(f"模型 JSON 解析失败: {text[:200]}") from exc
