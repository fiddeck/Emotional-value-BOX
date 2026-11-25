var api = require('../../utils/api.js');
var tap = require('../../utils/tap.js');

Page({
  data: {
    prompt: '',
    budget: null,
    input: '',
    messages: [],
    result: null,
    busy: false
  },

  onLoad(query) {
    var prompt = query && query.prompt ? decodeURIComponent(query.prompt) : '';
    var budget = query && query.budget !== undefined && query.budget !== '' ? parseInt(query.budget, 10) : null;
    this.setData({ prompt: prompt, budget: budget });
    if (prompt) this.analyze(prompt);
  },

  analyze(prompt) {
    var self = this;
    self.setData({ busy: true });
    var messages = self.data.messages.concat([{ role: 'user', text: prompt }]);
    self.setData({ messages: messages });

    api.analyze(prompt, { budget: self.data.budget }).then(function (result) {
      getApp().globalData.analysis = result;
      var reply;
      if (result.intent === 'help') {
        reply = '我能做的：接住你的情绪、判断它有多重、再从本地方案库里给你抽一个小惊喜。';
      } else if (result.intent === 'query') {
        reply = '你的盲盒记录在「我的」里，点右上角返回后进去看看。';
      } else if (result.intent === 'custom') {
        var made = (result.customItems || [])[0];
        reply = result.prescription.empathy +
          (made ? '\n\n我为你定制了一条：「' + made.name + '」，可以在报告页看到。' : '');
      } else if (result.emotion.crisis) {
        reply = result.prescription.empathy;
      } else {
        reply = result.prescription.empathy;
      }
      var next = self.data.messages.concat([{ role: 'agent', text: reply }]);
      self.setData({ messages: next, result: result, busy: false });
    });
  },

  onInput(e) {
    this.setData({ input: e.detail.value });
  },

  onSend() {
    if (!tap.allow(this, 'send')) return;
    var text = (this.data.input || '').trim();
    if (!text || this.data.busy) return;
    this.setData({ input: '' });
    this.analyze(text);
  },

  goReport() {
    if (!tap.allow(this, 'report')) return;
    var r = this.data.result;
    if (!r) return;
    if (r.emotion && r.emotion.crisis) {
      my.navigateTo({ url: '/pages/report/report?crisis=1' });
      return;
    }
    my.navigateTo({ url: '/pages/report/report' });
  },

  goBack() {
    if (!tap.allow(this, 'back')) return;
    my.navigateBack();
  }
});
