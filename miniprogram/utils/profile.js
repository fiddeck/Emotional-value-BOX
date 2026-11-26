// 个人资料：本地昵称/头像 + 支付宝会员信息（昵称、头像）
var store = require('./store.js');

var DEFAULT = { nickname: '你', avatarText: '你', avatarUrl: '' };
var DAY_MS = 24 * 60 * 60 * 1000;
var API_TIMEOUT = 8000;

function load() {
  var saved = store.read('profile', null) || {};
  var merged = {
    nickname: saved.nickname || DEFAULT.nickname,
    avatarText: saved.avatarText || (saved.nickname ? saved.nickname.slice(0, 1) : DEFAULT.avatarText),
    avatarUrl: saved.avatarUrl || ''
  };
  if (merged.avatarText.length > 1) merged.avatarText = merged.avatarText.slice(0, 1);
  return merged;
}

function save(patch) {
  var next = load();
  if (patch.nickname !== undefined) {
    next.nickname = String(patch.nickname).slice(0, 12) || DEFAULT.nickname;
    next.avatarText = String(patch.avatarText || next.nickname.slice(0, 1)).slice(0, 1);
  }
  if (patch.avatarUrl !== undefined) next.avatarUrl = String(patch.avatarUrl || '');
  store.write('profile', next);
  return next;
}

// 兼容各版本/各端返回的字段名，统一成 { nickname, avatarUrl }
function pickUser(obj, depth) {
  if (!obj || typeof obj !== 'object' || depth > 3) return null;
  var nick = obj.nickName || obj.nickname || obj.nick_name || obj.userName ||
             obj.user_name || obj.nick || '';
  var avatar = obj.avatar || obj.avatarUrl || obj.avatar_url ||
               obj.headImgUrl || obj.head_img_url || '';
  if (nick || avatar) {
    return { nickname: String(nick || '').trim(), avatarUrl: String(avatar || '').trim() };
  }
  return pickUser(obj.userInfo, depth + 1) ||
         pickUser(obj.data, depth + 1) ||
         pickUser(obj.result, depth + 1);
}

// res.response 可能是 JSON 字符串，也可能已经是对象；还有 res.userInfo / 顶层字段
function extract(res) {
  if (!res) return null;
  var sources = [];
  var raw = res.response;
  if (typeof raw === 'string') {
    try { sources.push(JSON.parse(raw)); } catch (e) { /* 不是 JSON 就跳过 */ }
  } else if (raw && typeof raw === 'object') {
    sources.push(raw);
  }
  sources.push(res.userInfo, res.data, res);
  for (var i = 0; i < sources.length; i++) {
    var picked = pickUser(sources[i], 0);
    if (picked) return picked;
  }
  return null;
}

// 调用某个授权接口；超时/异常都返回 null，保证不会卡住页面
function callUserApi(name) {
  return new Promise(function (resolve) {
    if (typeof my === 'undefined' || typeof my[name] !== 'function') {
      resolve(null);
      return;
    }
    var settled = false;
    var timer = setTimeout(function () {
      if (settled) return;
      settled = true;
      resolve(null);
    }, API_TIMEOUT);

    function finish(value) {
      if (settled) return;
      settled = true;
      clearTimeout(timer);
      resolve(value);
    }

    try {
      my[name]({
        success: function (res) { finish(extract(res)); },
        fail: function () { finish(null); }
      });
    } catch (e) {
      finish(null);
    }
  });
}

/**
 * 同步支付宝昵称/头像。
 * 优先 my.getOpenUserInfo（需后台开通「获取会员基础信息」）；
 * 该接口不存在时退回 my.getAuthUserInfo（旧版兼容）。
 * 用户拒绝授权或接口失败时返回 null，本地资料保持不变。
 */
function syncFromAlipay() {
  var first = (typeof my !== 'undefined' && typeof my.getOpenUserInfo === 'function')
    ? callUserApi('getOpenUserInfo')
    : Promise.resolve(null);

  return first.then(function (info) {
    if (info) return info;
    if (typeof my !== 'undefined' && typeof my.getAuthUserInfo === 'function' &&
        typeof my.getOpenUserInfo !== 'function') {
      return callUserApi('getAuthUserInfo');
    }
    return null;
  }).then(function (info) {
    if (!info || (!info.nickname && !info.avatarUrl)) return null;
    return save({
      nickname: info.nickname || load().nickname,
      avatarText: info.nickname ? info.nickname.slice(0, 1) : undefined,
      avatarUrl: info.avatarUrl
    });
  });
}

// ---------- 陪伴天数（按注册时间推算，与抽盒次数无关） ----------
function ensureRegistered() {
  var ts = store.read('registeredAt', 0);
  if (typeof ts !== 'number' || !ts) {
    ts = Date.now();
    store.write('registeredAt', ts);
  }
  return ts;
}

// 完整经过的自然日数；注册当天为 0
function nights(now) {
  var start = ensureRegistered();
  var diff = (typeof now === 'number' ? now : Date.now()) - start;
  if (diff <= 0) return 0;
  return Math.floor(diff / DAY_MS);
}

// 清理本地数据时调用：从今天重新开始计算
function resetRegistration() {
  var ts = Date.now();
  store.write('registeredAt', ts);
  return ts;
}

module.exports = {
  DEFAULTS: DEFAULT,
  load: load,
  save: save,
  syncFromAlipay: syncFromAlipay,
  ensureRegistered: ensureRegistered,
  nights: nights,
  resetRegistration: resetRegistration,
  // 导出给测试用
  _extract: extract
};
