/**
 * 个人资料模块回归：默认头像"你"、昵称保存、字符截断、收藏移除。
 * 用法：node tools/check_profile.js
 */
'use strict';
const path = require('path');

const storage = {};
global.my = {
  getStorageSync: (o) => ({ data: storage[o.key] }),
  setStorageSync: (o) => { storage[o.key] = o.data; }
};

const profile = require(path.resolve(__dirname, '../miniprogram/utils/profile.js'));
const store = require(path.resolve(__dirname, '../miniprogram/utils/store.js'));

let failed = 0;
const check = (cond, msg) => { if (!cond) { failed++; console.log('FAIL ' + msg); } else { console.log('PASS ' + msg); } };

const p0 = profile.load();
check(p0.nickname === '你' && p0.avatarText === '你', '默认昵称与头像都是「你」: ' + JSON.stringify(p0));

const p1 = profile.save({ nickname: '小周' });
check(p1.nickname === '小周' && p1.avatarText === '小', '保存昵称后头像取首字: ' + JSON.stringify(p1));
check(profile.load().nickname === '小周', '昵称持久化');

const p2 = profile.save({ nickname: '这是一个超过十二个字的超长昵称试试看' });
check(p2.nickname.length <= 12, '昵称截断到 12 字: ' + p2.nickname);

const p3 = profile.save({ nickname: '' });
check(p3.nickname === '你', '空昵称回退默认值: ' + p3.nickname);

store.write('favorites', [
  { id: 'movie-45', name: '一张电影票', emoji: '🎬', price: 45 },
  { id: 'cat-39', name: '猫咖一小时', emoji: '🐱', price: 39 }
]);
// 花费只统计「去下单」，抽盒不计钱
store.write('history', [
  { id: 'movie-45', name: '一张电影票', emoji: '🎬', price: 45, levelName: '中度低落', label: '委屈', at: 1 },
  { id: 'cat-39', name: '猫咖一小时', emoji: '🐱', price: 39, levelName: '轻度郁闷', label: '疲惫', at: 2 }
]);
store.clearOrders();
check(store.stats().saved === 0, '只抽盒不下单时花费为 0');
store.addOrder({ id: 'movie-45', name: '一张电影票', emoji: '🎬', price: 45 });
check(store.stats().saved === 45, '下单后计入 45 元');
store.addOrder({ id: 'cat-39', name: '猫咖一小时', emoji: '🐱', price: 39 });
check(store.stats().saved === 84 && store.stats().orders === 2, '两笔订单累计 84 元');
store.clearOrders();
check(store.stats().saved === 0, '清空订单后归 0');

store.write('favorites', [
  { id: 'movie-45', name: '一张电影票', emoji: '🎬', price: 45 },
  { id: 'cat-39', name: '猫咖一小时', emoji: '🐱', price: 39 }
]);
const list = store.removeFavorite('movie-45');
check(list.length === 1 && list[0].id === 'cat-39', '移除收藏只删指定条目');
check(store.favorites().length === 1, '移除结果落盘');

// 陪伴天数：按注册时间推算，与抽盒次数无关
const t0 = profile.ensureRegistered();
check(typeof t0 === 'number' && t0 > 0, '首次调用写入注册时间');
check(profile.nights(t0) === 0, '注册当天为 0 个夜晚');
check(profile.nights(t0 + 3 * 24 * 3600 * 1000) === 3, '三天后为 3 个夜晚');
check(profile.nights(t0 + 23 * 3600 * 1000) === 0, '不满一天仍算 0');
const t1 = profile.resetRegistration();
check(t1 >= t0, '重置后注册时间更新');
check(profile.nights(t1) === 0, '重置后归 0');

// ---------- 支付宝会员信息解析（兼容多种返回形态） ----------
const ex = profile._extract;
check(JSON.stringify(ex({ response: JSON.stringify({ nickName: '阿屿', avatar: 'https://a/1.png' }) })) ===
      JSON.stringify({ nickname: '阿屿', avatarUrl: 'https://a/1.png' }), '字符串 response 可解析');
check(JSON.stringify(ex({ response: { nickName: '小屿', avatarUrl: 'https://a/2.png' } })) ===
      JSON.stringify({ nickname: '小屿', avatarUrl: 'https://a/2.png' }), '对象 response 可解析');
check(ex({ userInfo: { nickname: '屿屿', headImgUrl: 'https://a/3.png' } }).avatarUrl === 'https://a/3.png',
      '顶层 userInfo 可解析');
check(ex({ response: { data: { nick_name: '兜底', avatar_url: 'https://a/4.png' } } }).nickname === '兜底',
      '嵌套 data + 下划线字段可解析');
check(ex({ response: '{}' }) === null, '空对象返回 null');
check(ex(null) === null, 'null 输入返回 null');

// ---------- syncFromAlipay 端到端 ----------
const withApi = (name, impl) => {
  global.my.getOpenUserInfo = undefined;
  global.my.getAuthUserInfo = undefined;
  if (impl) global.my[name] = impl;
};

(async () => {
  withApi('getOpenUserInfo', (opt) => opt.success({
    response: JSON.stringify({ nickName: '支付宝用户', avatar: 'https://a/5.png' })
  }));
  const s1 = await profile.syncFromAlipay();
  check(s1 && s1.nickname === '支付宝用户' && s1.avatarUrl === 'https://a/5.png', 'getOpenUserInfo 成功写入资料');

  withApi('getOpenUserInfo', (opt) => opt.fail({ error: 1 }));
  const before = profile.load();
  const s2 = await profile.syncFromAlipay();
  check(s2 === null && profile.load().nickname === before.nickname, '用户拒绝授权时保持原资料');

  withApi('getAuthUserInfo', (opt) => opt.success({ userInfo: { nickName: '旧接口', avatar: 'https://a/6.png' } }));
  const s3 = await profile.syncFromAlipay();
  check(s3 && s3.nickname === '旧接口', '无 getOpenUserInfo 时退回 getAuthUserInfo');

  withApi(null, null);
  const s4 = await profile.syncFromAlipay();
  check(s4 === null, '两个接口都没有时安全返回 null');

  console.log(failed === 0 ? '\nALL PASS' : '\n' + failed + ' failed');
  process.exit(failed === 0 ? 0 : 1);
})();
