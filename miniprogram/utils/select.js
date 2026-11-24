// 方案筛选 + 盲盒抽取：与 core/catalog.py、core/blindbox.py 同一策略。
// 没有模型时也要有变化：候选在加权窗口里随机抽，种子由 (句子, 第几次) 决定。
var DATA = require('./data.js');

var WINDOW_FACTOR = 4;

function items() { return DATA.CATALOG.items; }
function bonuses() { return DATA.CATALOG.bonuses || []; }

function byId(id) {
  var all = items();
  for (var i = 0; i < all.length; i++) if (all[i].id === id) return all[i];
  return null;
}

function tierName(tier) {
  var t = DATA.CATALOG.tiers[tier];
  return t ? t.name : tier;
}

function keywordsOf(prompt) {
  var vocab = {};
  items().forEach(function (it) {
    vocab[it.category] = 1;
    it.tags.forEach(function (tag) { vocab[tag] = 1; });
  });
  var out = [];
  for (var w in vocab) if (prompt.indexOf(w) >= 0) out.push(w);
  return out;
}

// 轻量确定性随机数（同一 seed 同一序列，方便复现）
function rngFrom(seed) {
  var s = seed >>> 0;
  return function () {
    s = (s + 0x6D2B79F5) >>> 0;
    var t = s;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function hashSeed(str) {
  var h = 2166136261;
  for (var i = 0; i < str.length; i++) {
    h ^= str.charCodeAt(i);
    h = Math.imul(h, 16777619) >>> 0;
  }
  return h >>> 0;
}

function weightedSample(pool, k, rand) {
  var remaining = pool.slice();
  var chosen = [];
  while (remaining.length && chosen.length < k) {
    var total = 0;
    var weights = remaining.map(function (it) {
      var w = Math.max(1, it.heal_score);
      total += w;
      return w;
    });
    var r = rand() * total;
    var acc = 0;
    var idx = remaining.length - 1;
    for (var i = 0; i < remaining.length; i++) {
      acc += weights[i];
      if (r <= acc) { idx = i; break; }
    }
    chosen.push(remaining[idx]);
    remaining.splice(idx, 1);
  }
  return chosen;
}

function select(level, budget, prompt, limit, pad, seed) {
  limit = limit || 3;
  pad = pad === undefined ? true : pad;

  var pool = items().filter(function (it) { return it.tier === level; });
  if (!pool.length) pool = items();
  var kw = keywordsOf(prompt || '');

  function score(it) {
    var s = it.heal_score;
    if (typeof budget === 'number') s += it.price <= budget ? 8 : -60;
    var hay = it.name + it.category + ' ' + it.tags.join(' ');
    for (var i = 0; i < kw.length; i++) if (hay.indexOf(kw[i]) >= 0) s += 6;
    return s;
  }

  var ranked = pool.slice().sort(function (a, b) { return score(b) - score(a); });
  var affordable = ranked.filter(function (it) {
    return typeof budget !== 'number' || it.price <= budget;
  });
  if (!affordable.length) affordable = items().filter(function (it) { return it.price === 0; });

  var window_ = affordable.slice(0, Math.max(limit * WINDOW_FACTOR, limit));
  var rand = rngFrom(typeof seed === 'number' ? seed : (Date.now() ^ Math.floor(Math.random() * 1e9)));
  var chosen = weightedSample(window_, limit, rand);

  if (pad && chosen.length < limit) {
    items().forEach(function (it) {
      if (chosen.length >= limit) return;
      if (it.price === 0 && !chosen.some(function (c) { return c.id === it.id; })) chosen.push(it);
    });
  }
  return chosen;
}

// 可复现种子：同一句话 + 第几次抽 -> 同一个盲盒
function seedFor(prompt, drawIndex) {
  return hashSeed((prompt || '') + '|' + (drawIndex || 0));
}

function draw(candidates, prompt, excludeIds, drawIndex) {
  if (!candidates || !candidates.length) return null;
  var exclude = excludeIds || [];
  var pool = candidates.filter(function (c) { return exclude.indexOf(c.id) < 0; });
  if (!pool.length) pool = candidates;

  var rand = rngFrom(seedFor(prompt, drawIndex));
  var weights = pool.map(function (c, i) { return Math.max(1, c.heal_score - 6 * i); });
  var total = weights.reduce(function (a, b) { return a + b; }, 0);
  var r = rand() * total;
  var acc = 0;
  for (var i = 0; i < pool.length; i++) {
    acc += weights[i];
    if (r <= acc) return pool[i];
  }
  return pool[pool.length - 1];
}

function pickBonus(seed) {
  var list = bonuses();
  if (!list.length) return '';
  return list[seed % list.length];
}

module.exports = {
  items: items, byId: byId, tierName: tierName, select: select, draw: draw,
  seedFor: seedFor, pickBonus: pickBonus, hashSeed: hashSeed, rngFrom: rngFrom
};
