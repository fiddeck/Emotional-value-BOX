// 个人资料：本地昵称/头像，预留支付宝昵称头像接入
var store = require('./store.js');

var DEFAULT = { nickname: '你', avatarText: '你', avatarUrl: '' };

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

module.exports = { DEFAULTS: DEFAULT, load: load, save: save, syncFromAlipay: syncFromAlipay };
