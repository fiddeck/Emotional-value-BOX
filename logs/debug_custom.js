const path = require('path');
const ROOT = path.resolve(__dirname, '..');
const storage = {};
global.my = { getStorageSync: (o) => ({ data: storage[o.key] }), setStorageSync: (o) => { storage[o.key] = o.data; }, showToast: () => {}, request: (o) => o.fail({}) };
global.getApp = () => ({ globalData: { config: { backendUrl: '' }, analysis: null } });
const api = require(path.join(ROOT, 'miniprogram/utils/api.js'));
api.analyze('让千问帮我定制一个没人想到的放松方案', {}).then(r => {
  console.log('intent', r.intent, 'customItems', (r.customItems||[]).length);
  console.log('candidates', r.candidates.map(c => c.id + ':' + c.source));
  console.log('pool', (r.pool||[]).length, (r.pool||[]).map(c=>c.id).join(','));
});
