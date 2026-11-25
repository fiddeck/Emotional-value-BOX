// 点击节流：同一页面同一动作 2 秒内只响应一次，避免连点导致重复跳转/重复下单
var GAP = 2000;

var weak = typeof WeakMap !== 'undefined' ? new WeakMap() : null;
var fallback = {};
var seq = 0;

function bucket(ctx) {
  if (weak) {
    var rec = weak.get(ctx);
    if (!rec) {
      rec = {};
      weak.set(ctx, rec);
    }
    return rec;
  }
  if (!ctx.__tapId) ctx.__tapId = 'p' + (++seq);
  if (!fallback[ctx.__tapId]) fallback[ctx.__tapId] = {};
  return fallback[ctx.__tapId];
}

/**
 * 是否允许这次点击。
 * @param ctx 页面实例（this）
 * @param key 动作标识，同一个按钮用同一个 key
 * @param gap 间隔毫秒，默认 2000
 */
function allow(ctx, key, gap) {
  var now = Date.now();
  var rec = bucket(ctx);
  var wait = typeof gap === 'number' ? gap : GAP;
  if (rec[key] && now - rec[key] < wait) return false;
  rec[key] = now;
  return true;
}

module.exports = { allow: allow, GAP: GAP };
