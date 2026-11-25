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

console.log(failed === 0 ? '\nALL PASS' : '\n' + failed + ' failed');
process.exit(failed === 0 ? 0 : 1);
