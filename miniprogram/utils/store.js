// 本地存储：历史记录、情绪日历、收藏
function read(key, fallback) {
  try {
    var res = my.getStorageSync({ key: key });
    return res && res.data !== undefined && res.data !== null ? res.data : fallback;
  } catch (e) {
    return fallback;
  }
}

function write(key, data) {
  try {
    my.setStorageSync({ key: key, data: data });
  } catch (e) {
    // 忽略：存储失败不影响体验
  }
}

function history() { return read('history', []); }

// 抽盒次数：每次"开盲盒"自增，用来换一个结果
function drawCount() { return read('drawCount', 0); }

function bumpDraw() {
  var n = drawCount() + 1;
  write('drawCount', n);
  return n;
}

// 最近抽到过的方案 id，用于"再抽一个"时排除
function recentDrawnIds(n) {
  return history().slice(0, n || 3).map(function (r) { return r.id; });
}

function addHistory(record) {
  var list = history();
  list.unshift(record);
  write('history', list.slice(0, 60));
}

// 订单：只有点了「去下单」才记录，用于统计"为情绪花的钱"
function orders() { return read('orders', []); }

function addOrder(item) {
  var list = orders();
  list.unshift({
    id: item.id,
    name: item.name,
    emoji: item.emoji,
    price: Number(item.price) || 0,
    at: Date.now()
  });
  write('orders', list.slice(0, 200));
}

function clearOrders() { write('orders', []); }

function favorites() { return read('favorites', []); }

function removeFavorite(itemId) {
  var list = favorites().filter(function (f) { return f.id !== itemId; });
  write('favorites', list);
  return list;
}

function toggleFavorite(item) {
  var list = favorites();
  var idx = -1;
  for (var i = 0; i < list.length; i++) if (list[i].id === item.id) idx = i;
  if (idx >= 0) list.splice(idx, 1);
  else list.unshift({ id: item.id, name: item.name, emoji: item.emoji, price: item.price });
  write('favorites', list);
  return idx < 0;
}

function stats() {
  var list = history();
  var paid = orders();
  var counts = {};
  list.forEach(function (r) {
    counts[r.levelName] = (counts[r.levelName] || 0) + 1;
  });
  // 花费只统计真正点过「去下单」的方案，抽盒本身不计钱
  return {
    total: list.length,
    counts: counts,
    orders: paid.length,
    saved: paid.reduce(function (a, r) { return a + (Number(r.price) || 0); }, 0)
  };
}

module.exports = { read: read, write: write, history: history, addHistory: addHistory,
                   favorites: favorites, toggleFavorite: toggleFavorite, stats: stats,
                   drawCount: drawCount, bumpDraw: bumpDraw, recentDrawnIds: recentDrawnIds,
                   removeFavorite: removeFavorite,
                   orders: orders, addOrder: addOrder, clearOrders: clearOrders };
