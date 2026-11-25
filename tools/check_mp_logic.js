/**
 * 小程序业务逻辑回归（Node 里 stub my / getApp）：
 * 1) 本地规则模式：与 Python 检测入口对同一句话给出一致的情绪结论；
 * 2) 模型模式：stub my.request 返回 picks，验证 id 白名单、去重、补齐、排序生效。
 * 用法：node tools/check_mp_logic.js
 */
'use strict';

const path = require('path');
const fs = require('fs');

const ROOT = path.resolve(__dirname, '..');
const storage = {};
const app = { globalData: { config: { backendUrl: '' }, analysis: null } };
let requestHandler = null;

global.my = {
  getStorageSync: (opt) => ({ data: storage[opt.key] }),
  setStorageSync: (opt) => { storage[opt.key] = opt.data; },
  showToast: () => {},
  request: (opt) => requestHandler(opt)
};
global.getApp = () => app;

const api = require(path.join(ROOT, 'miniprogram/utils/api.js'));
const custom = require(path.join(ROOT, 'miniprogram/utils/custom.js'));
const samples = JSON.parse(fs.readFileSync(path.join(ROOT, 'assets/samples.json'), 'utf8')).samples;
const catalogIds = new Set(
  JSON.parse(fs.readFileSync(path.join(ROOT, 'assets/catalog.json'), 'utf8')).items.map((i) => i.id)
);

let failed = 0;
const ok = (cond, label) => {
  if (!cond) { failed++; console.log('FAIL ' + label); }
};

(async () => {
  // ---------- 1. 本地规则模式 ----------
  console.log('== 本地规则模式 ==');
  app.globalData.config.backendUrl = '';
  for (const s of samples.filter((x) => x.expect_level)) {
    const result = await api.analyze(s.prompt, {});
    const level = result.emotion && result.emotion.level;
    if (result.emotion.crisis) {
      ok(result.candidates.length === 0, s.id + ' crisis 不应有候选');
      console.log('PASS ' + s.id + ' -> crisis（不推荐消费）');
      continue;
    }
    ok(level === s.expect_level, s.id + ' level=' + level + ' expect=' + s.expect_level);
    ok(result.candidates.length === 3, s.id + ' candidates=' + result.candidates.length);
    ok(result.picksSource === 'rules', s.id + ' picksSource=' + result.picksSource);
    const box = api.drawBox(result);
    ok(!!box, s.id + ' 无盲盒');
    ok(result.candidates.every((c) => catalogIds.has(c.id)), s.id + ' 出现非法 id');
    console.log('PASS ' + s.id + ' ' + s.prompt.slice(0, 16) + ' -> ' + result.emotion.levelName +
                ' / ' + (box ? box.item.name : '—'));
  }

  // ---------- 1b. 连抽两次必须换结果 ----------
  console.log('\n== 重抽变化 ==');
  app.globalData.config.backendUrl = '';
  const dr = await api.analyze('今天被领导当众批评了，觉得自己特别没用', {});
  const b1 = api.drawBox(dr);
  const b2 = api.drawBox(dr);
  ok(!!b1 && !!b2, '重抽无结果');
  ok(b1.item.id !== b2.item.id, '两次抽到同一个方案: ' + b1.item.id);
  console.log('PASS 第一次=' + b1.item.id + ' 第二次=' + b2.item.id);

  // ---------- 2. 模型模式：picks 生效 ----------
  console.log('\n== 模型模式 ==');
  app.globalData.config.backendUrl = 'https://mock.local';
  requestHandler = (opt) => {
    const pool = opt.data.candidates;
    // 故意给：一个编造 id + 池内最后一个 + 池内第一个（倒序），验证白名单与排序
    opt.success({ data: { ok: true, empathy: '模型共情：' + '嗯'.repeat(30),
      picks: [
        { id: 'ghost-999', reason: '编造的商品' },
        { id: pool[pool.length - 1].id, reason: '模型觉得这个最贴' },
        { id: pool[0].id, reason: '模型觉得这个也行' }
      ] } });
  };
  const r1 = await api.analyze('今天被领导当众批评了，觉得自己特别没用', {});
  ok(r1.picksSource === 'model', 'picksSource=' + r1.picksSource);
  ok(r1.candidates.length === 3, 'candidates=' + r1.candidates.length);
  ok(r1.candidates.every((c) => catalogIds.has(c.id)), '模型模式出现非法 id');
  ok(!r1.candidates.some((c) => c.id === 'ghost-999'), '编造 id 未被过滤');
  ok(r1.candidates[0].reason === '模型觉得这个最贴', '模型顺序未生效: ' + (r1.candidates[0].reason || ''));
  ok(r1.modelUsed === true, 'modelUsed 未置位');
  console.log('PASS 模型 picks 生效 order=' + r1.candidates.map((c) => c.id).join(','));

  // ---------- 3. 模型给空 picks：退回规则 ----------
  requestHandler = (opt) => opt.success({ data: { ok: true, empathy: 'x', picks: [] } });
  const r2 = await api.analyze('最近加班到崩溃，每天回家只想躺着', {});
  ok(r2.candidates.length === 3, '空 picks 未补齐');
  ok(r2.picksSource === 'rules', '空 picks 应退回 rules，实际 ' + r2.picksSource);
  console.log('PASS 空 picks 退回规则 order=' + r2.candidates.map((c) => c.id).join(','));

  // ---------- 4. 后端不可用：保留本地结论 ----------
  requestHandler = (opt) => opt.fail({ error: 1 });
  const r3 = await api.analyze('有点烦，楼下咖啡续个命就行，预算 20 元', {});
  ok(r3.candidates.length === 3, '后端失败后候选异常');
  ok(r3.modelUsed === false, '后端失败不应标记 modelUsed');
  console.log('PASS 后端失败降级 order=' + r3.candidates.map((c) => c.id).join(','));

  // ---------- 4b. 明确要求定制（离线也要有回应） ----------
  console.log('\n== 定制请求 ==');
  app.globalData.config.backendUrl = '';
  requestHandler = (opt) => opt.fail({});
  const rc = await api.analyze('让千问帮我定制一个没人想到的放松方案', {});
  ok(rc.intent === 'custom', 'intent=' + rc.intent);
  ok(rc.candidates.length === 3, 'candidates=' + rc.candidates.length);
  ok(rc.candidates[0].source === 'local', '首条是本地组合: ' + rc.candidates[0].source);
  ok((rc.customItems || []).length >= 1, 'customItems 非空');
  console.log('PASS 离线定制 -> ' + rc.candidates[0].name);

  // ---------- 5. 千问自定义条目 ----------
  console.log('\n== 自定义条目 ==');
  app.globalData.config.backendUrl = 'https://mock.local';
  requestHandler = (opt) => opt.success({ data: { ok: true, empathy: '定制共情',
    picks: [{ id: 'custom:0', reason: '模型为你想的一条' }],
    custom_items: [{ name: '深夜便利店热可可', price: 15, category: '口腹小确幸',
                     tags: ['热', '甜'], heal_score: 80, why: '今晚需要一点热的东西握在手里。' }] } });
  const r4 = await api.analyze('今天下雨，有点冷', { nonce: 101 });
  ok(r4.candidates.length === 3, '定制后候选数=' + r4.candidates.length);
  ok(r4.candidates[0].id.indexOf('custom-') === 0, '自定义条目排在第一位: ' + r4.candidates[0].id);
  ok(r4.candidates[0].name === '深夜便利店热可可', '自定义条目名称正确');
  ok(custom.load().length === 1, '自定义条目已存本地，数量=' + custom.load().length);

  const r5 = await api.analyze('今天下雨，有点冷', { nonce: 102 });
  ok(custom.load().length === 1, '同名条目不重复入库，数量=' + custom.load().length);
  ok(r5.candidates.some((c) => c.id.indexOf('custom-') === 0), '二次分析仍能命中自定义条目');

  // 超上限截断
  const many = [];
  for (let i = 0; i < 40; i++) many.push({ name: '条目' + i, price: 10 + i, why: 't' });
  custom.addMany(many);
  ok(custom.load().length === 30, '超过 30 条时截断到 30，实际=' + custom.load().length);

  console.log(failed === 0 ? '\nALL PASS' : '\n' + failed + ' 项失败');
  process.exit(failed === 0 ? 0 : 1);
})();
