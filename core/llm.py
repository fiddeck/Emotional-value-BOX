"""千问模型客户端：仅使用标准库（urllib），零第三方依赖。

环境变量（赛题预置，禁止硬编码）
- DASHSCOPE_API_KEY   Bearer token
- OPENAI_BASE_URL     兼容 OpenAI 格式的地址，**以 /v1 结尾** → 直接拼 /chat/completions
- DASHSCOPE_BASE_URL  DashScope 地址，**以 /api/v1 结尾** → 拼 /services/aigc/text-generation/generation

端点推导（按优先级尝试，任一可用即返回）
1. OPENAI_BASE_URL + /chat/completions                       （OpenAI 兼容格式，最常用）
2. OPENAI_BASE_URL 去掉 /v1 后 + /api/v1/services/aigc/...    （同主机的 DashScope 原生）
3. DASHSCOPE_BASE_URL + /services/aigc/text-generation/generation（DashScope 原生，路径与 /api/v1 正好衔接）
4. DASHSCOPE_BASE_URL + /chat/completions                    （网关把 /api/v1 做成 OpenAI 兼容时）

约定
- 只调用 Chat Completions / 原生文本生成，不用 Responses API、不用内置工具、不上传文件；
- 模型限定赛题白名单；
- 429 / 5xx / 超时按 Retry-After 与指数退避重试；
- 404 / 405 / 400 / 415 / 422 视为"端点形态不匹配"，自动换下一个候选端点；
- 401 / 403 视为鉴权问题，直接报错（换端点也没用）。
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
from urllib.parse import urlsplit

LOG = logging.getLogger("agent.llm")

ALLOWED_MODELS = (
    "deepseek-v4-flash", "deepseek-v4-flash-0731", "deepseek-v4-pro",
    "qwen3-tts-flash", "qwen3.6-flash", "qwen3.6-plus",
    "qwen3.7-max", "qwen3.7-plus", "qwen3.8-max",
)
DEFAULT_MODEL = "qwen3.6-flash"
FALLBACK_MODEL = "qwen3.6-plus"

_RETRY_HTTP = {408, 409, 425, 429, 500, 502, 503, 504}
_MISMATCH_HTTP = {400, 404, 405, 415, 422}      # 端点形态不对，换一个
_RETRY_HINTS = ("throttling", "requestlimit", "limitrequests", "rate limit",
                "ratelimit", "too many requests", "flow control", "quota",
                "allocated", "overload", "busy", "timeout")

_DEAD_ENDPOINTS: set[str] = set()


class LLMError(RuntimeError):
    """模型调用失败（重试耗尽或不可重试）。"""


def _env(name: str) -> str:
    return (os.environ.get(name) or "").strip().rstrip("/")


def endpoint_candidates() -> List[Tuple[str, str]]:
    """按优先级返回 [(url, style)]，全部由环境变量推导，不硬编码地址。"""
    out: List[Tuple[str, str]] = []

    openai_base = _env("OPENAI_BASE_URL")
    if openai_base:
        out.append((f"{openai_base}/chat/completions", "openai"))
        # 同主机的 DashScope 原生地址：只看 origin，不能把 /compatible-mode 带进去
        parts = urlsplit(openai_base)
        if parts.scheme and parts.netloc:
            root = f"{parts.scheme}://{parts.netloc}"
            out.append((f"{root}/api/v1/services/aigc/text-generation/generation",
                        "dashscope"))

    dash_base = _env("DASHSCOPE_BASE_URL")
    if dash_base:
        # 官方 DashScope 的 OpenAI 兼容地址在 /compatible-mode/v1，与 /api/v1 同主机不同前缀
        parts = urlsplit(dash_base)
        if parts.scheme and parts.netloc:
            root = f"{parts.scheme}://{parts.netloc}"
            out.append((f"{root}/compatible-mode/v1/chat/completions", "openai"))
        out.append((f"{dash_base}/services/aigc/text-generation/generation", "dashscope"))
        out.append((f"{dash_base}/chat/completions", "openai"))

    seen: set[str] = set()
    unique: List[Tuple[str, str]] = []
    for url, style in out:
        if url not in seen:
            seen.add(url)
            unique.append((url, style))
    return unique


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


def _content_text(value: Any) -> str:
    """兼容 content 为字符串或分段数组（[{type:text,text:...}]）两种返回。"""
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        parts = []
        for item in value:
            if isinstance(item, dict):
                parts.append(str(item.get("text") or ""))
            elif isinstance(item, str):
                parts.append(item)
        return "".join(parts)
    return ""


def _extract(style: str, data: Dict[str, Any]) -> str:
    try:
        if style == "openai":
            return _content_text(data["choices"][0]["message"]["content"])
        out = data.get("output") or {}
        if "choices" in out:
            return _content_text(out["choices"][0]["message"]["content"])
        return _content_text(out.get("text"))
    except (KeyError, IndexError, TypeError, AttributeError) as exc:
        raise LLMError(f"无法解析模型响应: {str(data)[:400]}") from exc


def _post_once(url: str, style: str, model: str, messages: List[Dict[str, str]],
               temperature: float, max_tokens: int, timeout: float,
               key: str) -> str:
    """发一次请求；失败抛原始异常，由调用方决定重试还是换端点。"""
    body = json.dumps(_payload(style, model, messages, temperature, max_tokens),
                      ensure_ascii=False).encode("utf-8")
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {key}"}
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return _extract(style, data)


def _sleep_backoff(attempt: int, deadline: Optional[float],
                   retry_after: Optional[float] = None) -> None:
    delay = retry_after if retry_after else min(2.0 ** attempt + random.uniform(0, 0.8), 20.0)
    if deadline is not None:
        delay = max(0.0, min(delay, deadline - time.monotonic()))
    LOG.info("backoff %.2fs", delay)
    time.sleep(delay)


def chat(messages: List[Dict[str, str]], *,
         model: str = DEFAULT_MODEL,
         temperature: float = 0.4,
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
    last_err = ""

    for url, style in candidates:
        for attempt in range(max_retries + 1):
            if deadline is not None and time.monotonic() >= deadline - 5:
                raise LLMError("接近整体执行时限，停止模型调用")
            try:
                text = _post_once(url, style, model, messages, temperature,
                                  max_tokens, timeout, key)
                LOG.info("model=%s style=%s attempt=%d ok chars=%d",
                         model, style, attempt, len(text))
                return text

            except urllib.error.HTTPError as exc:
                raw = exc.read().decode("utf-8", "replace")[:600]
                last_err = f"HTTP {exc.code}: {raw}"
                if exc.code in _MISMATCH_HTTP:
                    LOG.warning("端点 %s 形态不匹配(%s)，换下一个", url, exc.code)
                    _DEAD_ENDPOINTS.add(url)
                    break
                if exc.code in (401, 403):
                    raise LLMError(f"鉴权失败 {last_err}") from exc
                retryable = (exc.code in _RETRY_HTTP
                             or any(h in raw.lower() for h in _RETRY_HINTS))
                LOG.warning("model=%s attempt=%d %s retryable=%s",
                            model, attempt, last_err, retryable)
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
                if isinstance(reason, ConnectionRefusedError) or isinstance(exc, ConnectionRefusedError):
                    LOG.warning("端点 %s 连接被拒，跳过", url)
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


def env_status() -> Dict[str, Any]:
    """报告环境变量状态（不打印 Key 内容，只看是否设置与长度）。"""
    key = (os.environ.get("DASHSCOPE_API_KEY") or "").strip()
    openai_base = _env("OPENAI_BASE_URL")
    dash_base = _env("DASHSCOPE_BASE_URL")
    status = {
        "DASHSCOPE_API_KEY": ("已设置（长度 %d）" % len(key)) if key else "未设置",
        "OPENAI_BASE_URL": openai_base or "未设置",
        "DASHSCOPE_BASE_URL": dash_base or "未设置",
    }
    warnings: List[str] = []
    if openai_base and not openai_base.endswith("/v1"):
        warnings.append("OPENAI_BASE_URL 应以 /v1 结尾（当前不是，仍会尝试拼接）")
    if dash_base and not dash_base.endswith("/api/v1"):
        warnings.append("DASHSCOPE_BASE_URL 应以 /api/v1 结尾（当前不是，仍会尝试拼接）")
    if not openai_base and not dash_base:
        warnings.append("两个 BASE_URL 都没有设置，无法推导任何端点")
    return {"values": status, "warnings": warnings}


def probe(timeout: float = 30.0) -> Dict[str, Any]:
    """自检：报告环境变量、推导出的端点，并逐个探测可用性（不泄露 Key）。"""
    env = env_status()
    endpoints = endpoint_candidates()
    report: Dict[str, Any] = {
        "ok": False,
        "model": DEFAULT_MODEL,
        "env": env["values"],
        "warnings": env["warnings"],
        "endpoints": [],
    }

    key = (os.environ.get("DASHSCOPE_API_KEY") or "").strip()
    if not key:
        # 本地没有 Key 是正常现象：赛题检测环境会预置。
        report["reason"] = "missing_api_key"
        report["hint"] = ("缺少 DASHSCOPE_API_KEY。本地自测请先设置；"
                          "赛题检测环境由平台预置，无需设置。")
        report["endpoints"] = [{"endpoint": url, "style": style, "skipped": True,
                                "why": "缺少 API Key，未发起请求"}
                               for url, style in endpoints]
        return report

    if not endpoints:
        report["reason"] = "no_endpoint"
        report["hint"] = "请设置 OPENAI_BASE_URL（以 /v1 结尾）或 DASHSCOPE_BASE_URL（以 /api/v1 结尾）。"
        return report

    for url, style in endpoints:
        started = time.monotonic()
        item: Dict[str, Any] = {"endpoint": url, "style": style}
        try:
            text = _post_once(url, style, DEFAULT_MODEL,
                              [{"role": "user", "content": "只回复 OK 两个字母"}],
                              0.0, 16, timeout, key)
            item.update(ok=True, ms=int((time.monotonic() - started) * 1000),
                        reply=text[:40])
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode("utf-8", "replace")[:160]
            item.update(ok=False, status=exc.code,
                        ms=int((time.monotonic() - started) * 1000), error=raw)
            # 原生路径对部分模型不开放（DashScope 会返回 url error），属正常现象
            if style == "dashscope" and exc.code in (400, 404):
                item["note"] = "该模型在原生路径不可用，属正常；主链路走 OpenAI 兼容端点"
        except Exception as exc:      # noqa: BLE001 - 自检需要报告任何失败
            item.update(ok=False, ms=int((time.monotonic() - started) * 1000),
                        error=f"{type(exc).__name__}: {exc}")
        report["endpoints"].append(item)

    report["ok"] = any(item.get("ok") for item in report["endpoints"])
    if report["ok"]:
        failed = [i for i in report["endpoints"] if not i.get("ok")]
        if failed:
            report["hint"] = ("首个可用端点已足够；其余为兜底路径，失败不影响业务。"
                              "若主端点也失败，请把完整输出发给开发者。")
    else:
        report["hint"] = ("所有端点均不可用。请检查 Key 是否有效、BASE_URL 是否正确、"
                          "网络是否允许访问模型服务。")
    return report
