// 个人资料：本地昵称/头像，预留支付宝昵称头像接入
var store = require('./store.js');

var DEFAULT = { nickname: '你', avatarText: '你', avatarUrl: '' };
var DAY_MS = 24 * 60 * 60 * 1000;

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

// 支付宝昵称/头像：拿到就覆盖本地，拿不到就保持现状。
// 注意：my.getOpenUserInfo 需要用户授权，且部分版本已下线；
// 正式接入时应改为 my.getAuthCode + 后端换取用户信息（避免把用户信息暴露在前端）。
function syncFromAlipay() {
  return new Promise(function (resolve) {
    if (typeof my === 'undefined' || typeof my.getOpenUserInfo !== 'function') {
      resolve(null);
      return;
    }
    try {
      my.getOpenUserInfo({
        success: function (res) {
          var info = {};
          try {
            info = JSON.parse(res.response || '{}');
          } catch (e) {
            info = {};
          }
          var nick = info.nickName || info.nickname || (info.userInfo && info.userInfo.nickName) || '';
          var avatar = info.avatar || info.avatarUrl || (info.userInfo && info.userInfo.avatarUrl) || '';
          if (!nick && !avatar) {
            resolve(null);
            return;
          }
          var next = save({
            nickname: nick || load().nickname,
            avatarText: nick ? nick.slice(0, 1) : undefined,
            avatarUrl: avatar
          });
          resolve(next);
        },
        fail: function () {
          resolve(null);
        }
      });
    } catch (e) {
      resolve(null);
    }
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
  resetRegistration: resetRegistration
};
