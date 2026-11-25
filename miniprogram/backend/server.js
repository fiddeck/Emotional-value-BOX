/**
 * 心屿盲盒 · 模型代理后端（零第三方依赖，Node 18+）
 *
 * 职责边界：只做"把话讲得更温柔"这一件事，不做业务判断。
 * 情绪分级、选品、盲盒抽取全部在小程序端/检测入口本地完成，
 * 因此后端挂掉时小程序仍能完整运行（api.js 会自动降级）。
 *
 * 环境变量：
 *   DASHSCOPE_API_KEY   必填，模型调用密钥（只存在服务端）
 *   OPENAI_BASE_URL     可选，OpenAI 兼容地址，默认 DashScope 兼容模式
 *   DASHSCOPE_BASE_URL  可选，未设置 OPENAI_BASE_URL 时使用
 *   PORT                可选，默认 8787
 */
'use strict';

const http = require('http');

const PORT = parseInt(process.env.PORT || '8787', 10);
const MODEL = process.env.MODEL || 'qwen3.6-flash';
const ALLOWED_MODELS = new Set([
  'deepseek-v4-flash', 'deepseek-v4-flash-0731', 'deepseek-v4-pro',
  'qwen3-tts-flash', 'qwen3.6-flash', 'qwen3.6-plus',
  'qwen3.7-max', 'qwen3.7-plus', 'qwen3.8-max'
]);

const SYSTEM_PROMPT = [
  '你是「心屿盲盒」的决策智能体。',
  '你会收到用户原话、规则初判、以及候选方案清单。请：',
  '1) 判断情绪与强度；2) 从候选清单挑 3 个最适合此刻的方案（只能用清单里的 id，不能编造）；',
  '3) 每个方案给一句 30 字以内的具体理由。',
  '只输出 JSON：{"emotion_label":"情绪词","intensity":1-5,"empathy":"60-120字共情",',
  '"advice":"一句话建议","courage_line":"不超过20字",',
  '"picks":[{"id":"候选id或custom:0","reason":"30字以内理由"}],',
  '"custom_items":[{"name":"最多10字","price":39,"category":"分类",',
  '"tags":["标签"],"heal_score":85,"why":"为什么适合此刻，40字以内"}],',
  '"bonus":"一个今晚可执行的小彩蛋，20字以内"}',
  '如果候选清单里没有真正贴合的组合，你最多可以自己新建 2 条（custom_items），',
  '并在 picks 里用 custom:0 / custom:1 引用；没有合适的就返回空数组。',
  'bonus 要具体、便宜、今晚就能做。',
  '如果给了"换一批序号"或"排除 id"，请尽量给出与上次不同的组合。',
  '不评判、不讲道理、不说"想开点"。只输出 JSON。'
].join('');

function endpoint() {
  const openai = (process.env.OPENAI_BASE_URL || '').replace(/\/$/, '');
  if (openai) return openai + '/chat/completions';
  const dash = (process.env.DASHSCOPE_BASE_URL || '').replace(/\/$/, '');
  if (dash) return dash + '/chat/completions';
  return 'https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions';
}

function readBody(req) {
  return new Promise((resolve, reject) => {
    let raw = '';
    req.on('data', (chunk) => {
      raw += chunk;
      if (raw.length > 1e6) {
        reject(new Error('body too large'));
        req.destroy();
      }
    });
    req.on('end', () => {
      try { resolve(raw ? JSON.parse(raw) : {}); }
      catch (e) { reject(new Error('invalid json')); }
    });
    req.on('error', reject);
  });
}

function send(res, code, payload) {
  const body = JSON.stringify(payload);
  res.writeHead(code, {
    'Content-Type': 'application/json; charset=utf-8',
    'Access-Control-Allow-Origin': '*',
    'Access-Control-Allow-Headers': 'content-type',
    'Cache-Control': 'no-store'
  });
  res.end(body);
}

function extractJson(text) {
  const start = text.indexOf('{');
  const end = text.lastIndexOf('}');
  if (start < 0 || end <= start) throw new Error('no json in model output');
  return JSON.parse(text.slice(start, end + 1));
}

async function callModel(payload) {
  const key = process.env.DASHSCOPE_API_KEY;
  if (!key) throw new Error('missing DASHSCOPE_API_KEY');

  const candidates = Array.isArray(payload.candidates) ? payload.candidates.slice(0, 6) : [];
  const compact = candidates.map((c) => ({
    id: c.id, name: c.name, price: c.price,
    category: c.category, heal_score: c.heal_score, tags: c.tags
  }));

  const messages = [
    { role: 'system', content: SYSTEM_PROMPT },
    { role: 'user', content:
      '用户说：' + payload.prompt + '\n' +
      '本地判定：情绪=' + (payload.emotion_label || '未知') +
      '，等级=' + (payload.level || 'mild') +
      '，强度=' + (payload.intensity || 3) +
      '，预算=' + (payload.budget === null || payload.budget === undefined
        ? '不限' : payload.budget + ' 元') + '\n' +
      '候选方案（只能从中选，id 必须原样使用）：\n' + JSON.stringify(compact) + '\n' +
      '排除 id（换一批时尽量避开）：' + JSON.stringify(payload.exclude || []) + '\n' +
      '换一批序号：' + (payload.nonce || 0) +
      (payload.intent === 'custom'
        ? '\n用户明确要求你定制一条别处没有的方案：custom_items 必须返回 1-2 条，并在 picks 中用 custom:0 引用它。'
        : '') }
  ];

  // 允许请求指定模型（仍走白名单），否则用环境变量 MODEL
  const requested = payload && payload.model;
  const useModel = ALLOWED_MODELS.has(requested)
    ? requested
    : (ALLOWED_MODELS.has(MODEL) ? MODEL : 'qwen3.6-flash');

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 25000);
  let res;
  try {
    res = await fetch(endpoint(), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + key },
      signal: controller.signal,
      body: JSON.stringify({
        model: useModel,
        messages,
        temperature: 0.6,
        max_tokens: 600
      })
    });
  } finally {
    clearTimeout(timer);
  }

  if (!res.ok) throw new Error('model http ' + res.status);
  const data = await res.json();
  const text = data.choices && data.choices[0] && data.choices[0].message
    ? data.choices[0].message.content : '';
  return extractJson(text || '');
}

const server = http.createServer(async (req, res) => {
  if (req.method === 'OPTIONS') return send(res, 204, {});
  if (req.method === 'GET' && req.url === '/health') {
    return send(res, 200, { ok: true, model: MODEL });
  }
  if (req.method === 'POST' && req.url === '/api/decide') {
    try {
      const body = await readBody(req);
      if (!body.prompt) return send(res, 400, { ok: false, error: 'missing prompt' });

      const allowed = new Set((body.candidates || []).map((c) => c.id));
      const out = await callModel(body);
      // 服务端再校验一次 id，客户端还会校验一次：编造的 id 永不生效
      const picks = (Array.isArray(out.picks) ? out.picks : [])
        .filter((p) => p && allowed.has(p.id))
        .slice(0, 3)
        .map((p) => ({ id: p.id, reason: String(p.reason || '').slice(0, 80) }));

      return send(res, 200, {
        ok: true,
        empathy: String(out.empathy || '').slice(0, 300),
        advice: String(out.advice || '').slice(0, 120),
        courage_line: String(out.courage_line || '').slice(0, 40),
        bonus: String(out.bonus || '').slice(0, 40),
        picks,
        custom_items: (Array.isArray(out.custom_items) ? out.custom_items : [])
          .filter((c) => c && c.name && isFinite(Number(c.price)))
          .slice(0, 2)
          .map((c) => ({
            name: String(c.name).slice(0, 20),
            price: Number(c.price),
            category: String(c.category || '千问定制').slice(0, 10),
            tags: Array.isArray(c.tags) ? c.tags.slice(0, 3).map(String) : [],
            heal_score: Number(c.heal_score) || 82,
            why: String(c.why || '').slice(0, 60)
          }))
      });
    } catch (err) {
      return send(res, 502, { ok: false, error: String(err.message || err) });
    }
  }
  return send(res, 404, { ok: false, error: 'not found' });
});

server.listen(PORT, () => {
  console.log('heart-isle backend listening on :' + PORT + ' model=' + MODEL);
});
