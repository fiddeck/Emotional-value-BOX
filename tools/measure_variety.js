// 统计离线模式的随机性：同一句话连续抽 6 次盲盒、连续换 4 批方案
'use strict';
const path = require('path');
const ROOT = path.resolve(__dirname, '..');
const storage = {};
global.my = {
  getStorageSync: (o) => ({ data: storage[o.key] }),
  setStorageSync: (o) => { storage[o.key] = o.data; },
  showToast: () => {},
  request: (o) => o.fail({})
};
global.getApp = () => ({ globalData: { config: { backendUrl: '' } } });

const api = require(path.join(ROOT, 'miniprogram/utils/api.js'));

(async () => {
  const prompt = '今天被领导当众批评了，觉得自己特别没用';
  const base = await api.analyze(prompt, {});
  console.log('候选池  :', base.candidates.map((c) => c.id).join(', '));

  const boxes = [];
  for (let i = 0; i < 6; i++) {
    const b = api.drawBox(base);
    boxes.push(b.item.id + ' / ' + b.bonus.slice(0, 12));
  }
  console.log('连续抽 6 次:');
  boxes.forEach((b, i) => console.log('  ' + (i + 1) + '. ' + b));
  console.log('不同结果数:', new Set(boxes.map((b) => b.split(' / ')[0])).size);

  const sets = [];
  for (let i = 1; i <= 4; i++) {
    const r = await api.analyze(prompt, { nonce: Date.now() + i * 1000 });
    sets.push(r.candidates.map((c) => c.id).join(','));
  }
  console.log('连续换 4 批:');
  sets.forEach((s, i) => console.log('  ' + (i + 1) + '. ' + s));
  console.log('不同批次:', new Set(sets).size);
})();
