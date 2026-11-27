"""本地 mock 模型服务：用于在无 API Key 的开发机上做端到端联调。

模拟 OpenAI 兼容接口 POST /v1/chat/completions，并支持故障注入：
    MOCK_MODE=ok         正常返回
    MOCK_MODE=flaky      每个进程前 2 次返回 429（验证退避重试）
    MOCK_MODE=down       一直 503（验证降级到规则引擎）
用法：python tools/mock_llm_server.py [port]
"""
from __future__ import annotations

import json
import os
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MODE = os.environ.get("MOCK_MODE", "ok")
HIT_FILE = os.environ.get("MOCK_HIT_FILE", "")     # 每收到一次请求就追加一行，供测试统计调用次数
_hits = {"n": 0}

PLAIN_CRISIS = ("你说的这些，我听见了。这一刻不用一个人扛，"
                "请立刻联系一个此刻能陪着你的人，或拨打全国统一心理援助热线 12356。")
PLAIN_TEXT = "我能听懂你的情绪，然后帮你挑三个今晚就能做的方案。"


def _record_hit(path: str) -> None:
    if not HIT_FILE:
        return
    try:
        with open(HIT_FILE, "a", encoding="utf-8") as fh:
            fh.write(path + "\n")
    except OSError:
        pass

CONTENT = {
    "emotion_label": "委屈",
    "intensity": 4,
    "empathy": "被当众否定的时候，那种又羞又堵的感觉真的很难受。你没有小题大做，这件事换谁都会不好受。",
    "advice": "今晚先别复盘对错，给自己一个不需要解释的两小时。",
    "courage_line": "你没有做错什么。",
    "bonus": "给三年没联系的朋友发一句「突然想起你」。",
}

PICKS_MODE = os.environ.get("MOCK_PICKS", "model")   # model | bad | empty
CUSTOM_MODE = os.environ.get("MOCK_CUSTOM", "0") == "1"   # 1 = 模型现场定制一条


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):  # 静音
        pass

    def _send(self, code: int, payload: dict, extra_headers=None):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        for k, v in (extra_headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        _record_hit(self.path)
        # 只认 OpenAI 兼容路径，其余返回 404，用来验证端点自动切换
        if not self.path.endswith("/chat/completions"):
            self._send(404, {"error": {"message": "no such endpoint: " + self.path}})
            return
        _hits["n"] += 1
        n = _hits["n"]
        length = int(self.headers.get("Content-Length") or 0)
        req = json.loads(self.rfile.read(length) or b"{}")

        # 纯文本模式的系统提示（帮助/历史/危机）直接回一段自然语言，模拟模型不返回 JSON
        system_text = "".join(str(m.get("content") or "")
                              for m in req.get("messages", [])
                              if m.get("role") == "system")
        if "只输出这句话" in system_text or "只输出这段文字" in system_text:
            content = PLAIN_CRISIS if "危机" in system_text else PLAIN_TEXT
            self._send(200, {
                "id": "mock-plain-" + str(n),
                "object": "chat.completion",
                "model": "qwen3.6-flash",
                "choices": [{"index": 0, "message": {"role": "assistant", "content": content},
                             "finish_reason": "stop"}],
            })
            return
        # 把本地规则初判"回声"回来，模拟一个真实但守规矩的模型，便于验证融合逻辑
        user_text = ""
        for m in req.get("messages", []):
            if m.get("role") == "user":
                user_text = m.get("content", "")
        payload = dict(CONTENT)
        m_int = re.search(r"强度=(\d)", user_text)
        if m_int:
            payload["intensity"] = int(m_int.group(1))
        m_lab = re.search(r"主情绪=([^，,]+)", user_text)
        if m_lab:
            payload["emotion_label"] = m_lab.group(1).strip()

        # 从候选池里挑 3 个；故意倒序 + 跳选，用来验证"模型确实能改变排序"
        ids = re.findall(r'"id":"([^"]+)"', user_text)
        if PICKS_MODE == "bad":
            payload["picks"] = [{"id": "ghost-item-999", "reason": "编造的商品"}]
        elif PICKS_MODE == "empty":
            payload["picks"] = []
        else:
            order = [ids[i] for i in (len(ids) - 1, 0, len(ids) // 2)
                     if 0 <= i < len(ids)]
            payload["picks"] = [{"id": pid, "reason": "模拟模型理由：" + str(k + 1)}
                                for k, pid in enumerate(dict.fromkeys(order))]

        if CUSTOM_MODE:
            payload["custom_items"] = [{
                "name": "便利店热可可",
                "price": 15,
                "category": "口腹小确幸",
                "tags": ["热", "甜"],
                "heal_score": 80,
                "why": "今晚需要一点热的东西握在手里。",
            }]
            payload["picks"] = ([{"id": "custom:0", "reason": "模型替你定制的一条"}]
                                + payload.get("picks", [])[:2])

        if MODE == "down" or (MODE == "flaky" and n <= 2):
            code = 503 if MODE == "down" else 429
            self._send(code, {"error": {"code": "Throttling", "message": "mock limit"}},
                       {"Retry-After": "0"} if code == 429 else None)
            return

        self._send(200, {
            "id": "mock-" + str(n),
            "object": "chat.completion",
            "model": "qwen3.6-flash",
            "choices": [{
                "index": 0,
                "message": {"role": "assistant",
                            "content": json.dumps(payload, ensure_ascii=False)},
                "finish_reason": "stop",
            }],
            "usage": {"prompt_tokens": 100, "completion_tokens": 60, "total_tokens": 160},
        })


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 18089
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"mock llm server on http://127.0.0.1:{port} mode={MODE}", flush=True)
    srv.serve_forever()
