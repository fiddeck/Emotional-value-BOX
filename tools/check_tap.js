/** 点击节流回归：2 秒内同一动作只响应一次，不同动作/不同页面互不影响。 */
'use strict';
const path = require('path');
const tap = require(path.resolve(__dirname, '../miniprogram/utils/tap.js'));

let failed = 0;
const check = (cond, msg) => { if (!cond) { failed++; console.log('FAIL ' + msg); } else { console.log('PASS ' + msg); } };

const realNow = Date.now;
let now = 1700000000000;
Date.now = () => now;

const pageA = {};
const pageB = {};

check(tap.allow(pageA, 'go') === true, '第一次点击放行');
check(tap.allow(pageA, 'go') === false, '1ms 内再次点击被拦截');
now += 1999;
check(tap.allow(pageA, 'go') === false, '1999ms 时仍拦截');
now += 2;
check(tap.allow(pageA, 'go') === true, '超过 2000ms 后恢复');
check(tap.allow(pageA, 'other') === true, '不同动作互不影响');
check(tap.allow(pageB, 'go') === true, '不同页面互不影响');

Date.now = realNow;
console.log(failed === 0 ? '\nALL PASS' : '\n' + failed + ' failed');
process.exit(failed === 0 ? 0 : 1);
