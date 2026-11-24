var emotion = require('../../utils/emotion.js');

Page({
  data: {
    prompt: '',
    tags: ['委屈', '焦虑', '疲惫', '孤独', '内耗', '开心'],
    activeTag: '',
    budgets: [
      { label: '不花钱', value: 0 },
      { label: '50 以内', value: 50 },
      { label: '150 以内', value: 150 },
      { label: '都可以', value: null }
    ],
    budget: 50,
    lastRecord: null
  },

  onShow() {
    var store = require('../../utils/store.js');
    var list = store.history();
    this.setData({ lastRecord: list.length ? list[0] : null });
  },

  onInput(e) {
    this.setData({ prompt: e.detail.value, activeTag: '' });
  },

  onTagTap(e) {
    var tag = e.currentTarget.dataset.tag;
    var text = this.data.prompt;
    // 标签只是"提示词脚手架"，不覆盖用户已经写的原话
    var next = text ? text : '最近总是觉得' + tag;
    if (tag === '开心') next = text ? text : '今天有件小事让我挺开心的';
    this.setData({ activeTag: tag, prompt: next });
  },

  onBudgetTap(e) {
    this.setData({ budget: e.currentTarget.dataset.value });
  },

  onStart() {
    var prompt = (this.data.prompt || '').trim();
    if (!prompt) {
      my.showToast({ content: '先说一句现在的感受吧', type: 'none' });
      return;
    }
    var url = '/pages/chat/chat?prompt=' + encodeURIComponent(prompt) +
              '&budget=' + (this.data.budget === null ? '' : this.data.budget);
    my.navigateTo({ url: url });
  },

  goMine() {
    my.navigateTo({ url: '/pages/mine/mine' });
  }
});
