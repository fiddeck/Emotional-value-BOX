/**
 * 首页交互回归：标签按钮会不会覆盖用户输入 / 切换标签是否更新内容。
 * 用法：node tools/check_index_page.js
 */
'use strict';
const path = require('path');

let pageConfig = null;
global.Page = (cfg) => { pageConfig = cfg; };
global.my = { showToast: () => {}, navigateTo: () => {} };
global.getApp = () => ({ globalData: {} });

const storage = {};
global.my.getStorageSync = (o) => ({ data: storage[o.key] });
global.my.setStorageSync = (o) => { storage[o.key] = o.data; };

require(path.resolve(__dirname, '../miniprogram/pages/index/index.js'));

function freshPage() {
  const page = Object.assign({}, pageConfig);
  page.data = JSON.parse(JSON.stringify(pageConfig.data));
  page.setData = function (patch) { Object.assign(this.data, patch); };
  return page;
}

const tap = (page, tag) => page.onTagTap({ currentTarget: { dataset: { tag } } });
const type = (page, value) => page.onInput({ detail: { value } });

let failed = 0;
const check = (cond, msg) => { if (!cond) { failed++; console.log('FAIL ' + msg); } else { console.log('PASS ' + msg); } };

const p = freshPage();

tap(p, '委屈');
check(p.data.prompt.includes('委屈'), '点「委屈」填入对应句子: ' + p.data.prompt);

tap(p, '焦虑');
check(p.data.prompt.includes('焦虑') && !p.data.prompt.includes('委屈'),
      '切换到「焦虑」应替换而不是保留旧内容: ' + p.data.prompt);

type(p, '今天被领导骂了，我很难受');
tap(p, '疲惫');
check(p.data.prompt === '今天被领导骂了，我很难受',
      '用户自己写的原话不能被标签覆盖: ' + p.data.prompt);

tap(p, '疲惫');
check(p.data.prompt === '今天被领导骂了，我很难受' && p.data.activeTag === '',
      '用户内容保留时不覆盖、也不高亮');

const q = freshPage();
tap(q, '孤独');
check(q.data.prompt === '一个人待着，有点想找人说话', '新页面点「孤独」填入对应句子');
tap(q, '孤独');
check(q.data.prompt === '' && q.data.activeTag === '',
      '再次点击同一标签应清空: ' + JSON.stringify(q.data.prompt));

console.log(failed === 0 ? '\nALL PASS' : '\n' + failed + ' failed');
process.exit(failed === 0 ? 0 : 1);
