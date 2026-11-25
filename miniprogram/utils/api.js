// 业务编排（小程序端）：规则生成候选池，千问从池里挑 3 个并写理由，
// 客户端只接受池内 id；后端不可用时退回规则排序，功能不中断。
var emotion = require('./emotion.js');
var sel = require('./select.js');
var store = require('./store.js');
var custom = require('./custom.js');

function copy() {
  // data.js 体积较大，延迟到首次使用时读取
  return require('./data.js').COPY;
}

// 从多套话术里按种子选一条（没有模型时也不会每次都一样）
function pickText(table, label, seed) {
  var list = table[label] || table['平静'] || [''];
  return list[sel.rngFrom(seed)() * list.length | 0];
}

function parseBudget(prompt) {
  if (/免费|不花钱|白嫖|零元|(^|[^0-9])0\s*元/.test(prompt)) return 0;
  var m = prompt.match(/(?:预算|不超过|最多|控制在|只有)\s*(\d{1,5})/);
  if (m) return parseInt(m[1], 10);
  m = prompt.match(/(\d{1,5})\s*(?:元|块|rmb|RMB|￥|¥)/);
  if (m) return parseInt(m[1], 10);
  return null;
}

function levelHint(prompt) {
  if (prompt.indexOf('重度') >= 0) return 'severe';
  if (prompt.indexOf('中度') >= 0) return 'moderate';
  if (prompt.indexOf('轻度') >= 0) return 'mild';
  return null;
}

function classify(prompt) {
  if (/能做什么|怎么用|帮助|介绍|你是谁|功能/.test(prompt)) return 'help';
  if (/历史|记录|订单|上次|我的盲盒|收藏/.test(prompt)) return 'query';
  if (!/抽泣|抽空/.test(prompt) && /抽|盲盒|开一个|来一个/.test(prompt)) return 'draw';
  return 'vent';
}

// 校验模型给的 picks：id 必须在池内、去重、理由长度合理，不足用规则顺序补齐
function resolvePicks(raw, pool, limit, extra) {
  limit = limit || 3;
  var byId = {};
  pool.forEach(function (c) { byId[c.id] = c; });
  (extra || []).forEach(function (c, idx) { if (c) byId['custom:' + idx] = c; });
  var out = [];
  var seen = {};

  (Array.isArray(raw) ? raw : []).forEach(function (entry) {
    if (out.length >= limit) return;
    var id = typeof entry === 'string' ? entry : (entry && entry.id);
    var reason = entry && typeof entry === 'object' ? (entry.reason || '') : '';
    id = String(id || '').trim();
    if (!byId[id] || seen[id]) return;
    var item = JSON.parse(JSON.stringify(byId[id]));
    if (reason.length >= 4 && reason.length <= 80) item.reason = reason;
    seen[id] = true;
    out.push(item);
  });

  var source = out.length ? 'model' : 'rules';
  var fill = (extra || []).filter(Boolean).concat(pool);
  for (var i = 0; i < fill.length && out.length < limit; i++) {
    if (!seen[fill[i].id]) {
      out.push(JSON.parse(JSON.stringify(fill[i])));
      seen[fill[i].id] = true;
    }
  }
  return { candidates: out.slice(0, limit), source: source };
}

function analyzeLocal(prompt, opts) {
  opts = opts || {};
  var intent = classify(prompt);
  if (intent === 'help' || intent === 'query') {
    return { intent: intent, prompt: prompt };
  }

  var C = copy();
  var emo = emotion.detect(prompt);
  var hint = levelHint(prompt);
  if (hint) {
    emo.level = hint;
    for (var i = 0; i < require('./data.js').LEVEL_RULES.length; i++) {
      var rule = require('./data.js').LEVEL_RULES[i];
      if (rule[0] === hint) emo.levelName = rule[1];
    }
  }

  // 危机优先：不进入选品流程，也不调用模型
  if (emo.crisis) {
    return {
      intent: 'vent',
      prompt: prompt,
      emotion: emo,
      budget: null,
      pool: [],
      candidates: [],
      picksSource: 'rules',
      prescription: {
        empathy: C.CRISIS_REPLY,
        advice: C.ADVICE.crisis,
        courageLine: '你不需要一个人扛过今晚。',
        ritual: C.RITUALS.crisis
      },
      support: { hotlines: C.HOTLINES, note: '这一档不做消费推荐，先确保你的安全。' },
      degraded: false,
      modelUsed: false,
      createdAt: Date.now()
    };
  }

  var budget = typeof opts.budget === 'number' ? opts.budget : parseBudget(prompt);
  // 种子：同一句话 + 同一个换批次序号 -> 同一组候选；换一批/换时间 -> 不同
  var seed = sel.hashSeed(prompt + '|' + (opts.nonce || 0) + '|' + budget);
  var pool = sel.select(emo.level, budget, prompt, 6, false, seed);

  // 千问以前为"我"定制过的条目也参与候选：同档位优先，其次预算内其他档位
  var mine = custom.load();
  var ordered = mine.filter(function (it) { return it.tier === emo.level; })
    .concat(mine.filter(function (it) { return it.tier !== emo.level; }));
  ordered.forEach(function (item) {
    if (typeof budget === 'number' && item.price > budget) return;
    if (pool.some(function (p) { return p.id === item.id; })) return;
    if (pool.length >= 9) return;
    pool.push(custom.brief(item));
  });

  // 「换一批」：先排除已经看过的方案，再从同档位补齐
  var exclude = opts.exclude || [];
  if (exclude.length) {
    pool = pool.filter(function (c) { return exclude.indexOf(c.id) < 0; });
    var extra = sel.select(emo.level, budget, prompt, 12, false, seed + 1);
    extra.forEach(function (c) {
      if (pool.length >= 6) return;
      if (exclude.indexOf(c.id) >= 0) return;
      if (!pool.some(function (p) { return p.id === c.id; })) pool.push(c);
    });
  }
  if (pool.length < 3) {
    sel.items().forEach(function (it) {
      if (pool.length >= 3) return;
      if (it.price !== 0) return;
      if (!pool.some(function (p) { return p.id === it.id; })) pool.push(it);
    });
  }

  var empathy = pickText(C.EMPATHY, emo.label, seed ^ 0x5EED);
  if (emo.crisis) empathy = C.CRISIS_REPLY;

  return {
    intent: 'vent',
    prompt: prompt,
    emotion: emo,
    budget: budget,
    pool: pool,
    candidates: pool.slice(0, 3),
    picksSource: 'rules',
    prescription: {
      empathy: empathy,
      advice: emo.crisis ? C.ADVICE.crisis : (C.ADVICE[emo.level] || ''),
      courageLine: '今晚先把自己照顾好。',
      ritual: emo.crisis ? C.RITUALS.crisis : (C.RITUALS[emo.level] || C.RITUALS.mild)
    },
    support: emo.crisis ? { hotlines: C.HOTLINES, note: '这一档不做消费推荐，先确保你的安全。' } : null,
    exclude: exclude,
    nonce: opts.nonce || 0,
    modelBonus: '',
    degraded: false,
    modelUsed: false,
    createdAt: Date.now()
  };
}

// 后端模型决策：返回 picks 只在通过 id 白名单校验后才生效
function decide(result) {
  var app = getApp();
  var url = app && app.globalData && app.globalData.config ? app.globalData.config.backendUrl : '';
  if (!url) return Promise.resolve(result);

  var compact = result.pool.map(function (c) {
    return { id: c.id, name: c.name, price: c.price, category: c.category,
             heal_score: c.heal_score, tags: c.tags };
  });

  return new Promise(function (resolve) {
    my.request({
      url: url.replace(/\/$/, '') + '/api/decide',
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      data: {
        prompt: result.prompt,
        emotion_label: result.emotion.label,
        level: result.emotion.level,
        intensity: result.emotion.intensity,
        budget: result.budget,
        candidates: compact,
        exclude: result.exclude || [],
        nonce: result.nonce || 0
      },
      timeout: 35000,   // 千问首包偶发 20s+，给足时间；超时则自动降级，生成时间有点紧QwQ
      success: function (res) {
        var body = res.data || {};
        if (!body || !body.ok) return resolve(result);
        var rawCustom = Array.isArray(body.custom_items) ? body.custom_items : [];
        custom.addMany(rawCustom);
        // 按模型给出的顺序对齐：已存在的同名条目也要能被 custom:N 引用
        var saved = {};
        custom.load().forEach(function (it) { saved[it.name] = it; });
        var aligned = rawCustom.map(function (raw) {
          var name = String((raw && raw.name) || '').replace(/\s+/g, '').slice(0, 20);
          return saved[name] ? custom.brief(saved[name]) : null;
        });
        var resolved = resolvePicks(body.picks, result.pool, 3, aligned);
        result.customItems = aligned.filter(Boolean);
        result.customLibrarySize = custom.load().length;
        if (body.empathy) result.prescription.empathy = body.empathy;
        if (body.advice) result.prescription.advice = body.advice;
        if (body.courage_line) result.prescription.courageLine = body.courage_line;
        if (body.bonus) result.modelBonus = String(body.bonus).slice(0, 40);
        result.candidates = resolved.candidates;
        result.picksSource = resolved.source;
        result.modelUsed = true;
        resolve(result);
      },
      fail: function () {
        resolve(result);   // 网络不可用：保留本地结论
      }
    });
  });
}

function analyze(prompt, opts) {
  var local = analyzeLocal(prompt, opts);
  if (local.intent !== 'vent' || (local.emotion && local.emotion.crisis)) {
    return Promise.resolve(local);
  }
  return decide(local);
}

function drawBox(result) {
  // 每次开盒自增计数并排除最近抽到过的方案：再抽一个一定换结果
  var index = store.bumpDraw();
  var exclude = store.recentDrawnIds(1);   // 只排除刚抽到的，既不连抽同一个，又保留随机
  var box = sel.draw(result.candidates, result.prompt + '|' + result.emotion.level,
                     exclude, index);
  if (!box) return null;
  var picked = {
    item: box,
    tierName: sel.tierName(box.tier),
    reason: box.reason || box.why,
    surprise: box.surprise,
    // 有模型用模型生成的小彩蛋；没有就按"第几次抽"从本地彩蛋池里选一个
    bonus: result.modelBonus || sel.pickBonus(sel.seedFor(result.prompt + '|bonus', index)),
    drawIndex: index
  };
  store.addHistory({
    id: box.id,
    name: box.name,
    emoji: box.emoji,
    price: box.price,
    levelName: result.emotion.levelName,
    label: result.emotion.label,
    at: Date.now()
  });
  return picked;
}

module.exports = {
  analyze: analyze,
  analyzeLocal: analyzeLocal,
  drawBox: drawBox,
  resolvePicks: resolvePicks,
  parseBudget: parseBudget
};
