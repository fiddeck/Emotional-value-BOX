// 千问自定义放松条目：本地保存，最多 30 条，同名去重
var store = require('./store.js');

var CAP = 30;

function load() {
  var list = store.read('customItems', []);
  return Array.isArray(list) ? list.slice(-CAP) : [];
}

function save(list) {
  store.write('customItems', (list || []).slice(-CAP));
}

function makeId(name) {
  var h = 2166136261;
  var s = String(name || '');
  for (var i = 0; i < s.length; i++) {
    h ^= s.charCodeAt(i);
    h = Math.imul(h, 16777619) >>> 0;
  }
  return 'custom-' + h.toString(16);
}

function tierForPrice(price) {
  if (price <= 39) return 'mild';
  if (price <= 128) return 'moderate';
  if (price <= 600) return 'severe';
  return 'severe';
}

// 与 core/custom_store.py 同一套校验规则
function normalize(raw) {
  if (!raw || typeof raw !== 'object') return null;
  var name = String(raw.name || '').replace(/\s+/g, '').slice(0, 20);
  if (!name) return null;
  var price = Number(raw.price);
  if (!isFinite(price) || price < 0 || price > 600) return null;
  var heal = parseInt(raw.heal_score, 10);
  if (!isFinite(heal)) heal = 82;
  heal = Math.max(60, Math.min(95, heal));
  var category = String(raw.category || '千问定制').replace(/\s+/g, '').slice(0, 10) || '千问定制';
  var tags = Array.isArray(raw.tags) ? raw.tags.slice(0, 3).map(function (t) {
    return String(t).replace(/\s+/g, '').slice(0, 8);
  }).filter(Boolean) : [];
  var why = String(raw.why || '').replace(/\s+/g, ' ').trim().slice(0, 60);

  return {
    id: makeId(name),
    name: name,
    emoji: '✨',
    tier: tierForPrice(price),
    price: Math.round(price * 10) / 10,
    unit: '次',
    category: category,
    merchant: '千问为你定制',
    duration_min: 60,
    heal_score: heal,
    tags: tags.length ? tags : ['定制', '一个人也能去'],
    surprise: '这是千问为你想的一条，别处没有',
    why: why || '它刚好贴合你此刻的状态。',
    source: 'qwen',
    created_at: Date.now()
  };
}

function addMany(rawItems) {
  var current = load();
  var names = {};
  current.forEach(function (it) { names[it.name] = 1; });
  var added = [];

  (Array.isArray(rawItems) ? rawItems : []).forEach(function (raw) {
    var item = normalize(raw);
    if (!item || names[item.name]) return;
    names[item.name] = 1;
    current.push(item);
    added.push(item);
  });

  if (!added.length) return [];
  save(current);
  return added;
}

function brief(item) {
  return {
    id: item.id, name: item.name, emoji: item.emoji || '✨',
    tier: item.tier, price: item.price, unit: item.unit || '次',
    category: item.category, merchant: item.merchant || '千问为你定制',
    duration_min: item.duration_min || 60, heal_score: item.heal_score,
    tags: item.tags || [], surprise: item.surprise || '', why: item.why || '',
    source: 'qwen'
  };
}

function remove(id) {
  var list = load().filter(function (it) { return it.id !== id; });
  save(list);
  return list;
}

module.exports = { CAP: CAP, load: load, save: save, normalize: normalize,
                   addMany: addMany, brief: brief, remove: remove, makeId: makeId };
