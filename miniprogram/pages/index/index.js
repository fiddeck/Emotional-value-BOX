var store = require('../../utils/store.js');
var profile = require('../../utils/profile.js');
var tap = require('../../utils/tap.js');

// 标签对应的"脚手架"句子：只用于帮用户开口，不覆盖用户自己写的内容
var TAG_PHRASES = {
  '委屈': '今天被误解了，心里有点委屈',
  '焦虑': '最近总是很焦虑，脑子停不下来',
  '疲惫': '最近太累了，什么都不想做',
  '孤独': '一个人待着，有点想找人说话',
  '内耗': '一直在内耗，反复想同一件事',
  '开心': '今天有件小事让我挺开心的'
};

Page({
  data: {
    prompt: '',
    tags: ['委屈', '焦虑', '疲惫', '孤独', '内耗', '开心'],
    activeTag: '',
    tagText: '',          // 上一次由标签生成的内容，用于判断"能否被覆盖"
    budgets: [
      { label: '不花钱', value: 0 },
      { label: '50 以内', value: 50 },
      { label: '150 以内', value: 150 },
      { label: '都可以', value: null }
    ],
    budget: 50,
    lastRecord: null,
    nickname: '你',
    avatarText: '你'
  },

  onShow() {
    var list = store.history();
    var p = profile.load();
    this.setData({
      lastRecord: list.length ? list[0] : null,
      nickname: p.nickname,
      avatarText: p.avatarText
    });
  },

  // 用户手动编辑：只要内容和"标签生成的句子"不同，就认为是他自己的话
  onInput(e) {
    var value = e.detail.value;
    var sameAsTag = value === this.data.tagText;
    this.setData({
      prompt: value,
      tagText: sameAsTag ? this.data.tagText : '',
      activeTag: sameAsTag ? this.data.activeTag : ''
    });
  },

  onTagTap(e) {
    var tag = e.currentTarget.dataset.tag;
    var prompt = this.data.prompt || '';

    // 再次点击已选标签 = 取消，方便重新写
    if (this.data.activeTag === tag && prompt === this.data.tagText) {
      this.setData({ activeTag: '', tagText: '', prompt: '' });
      return;
    }

    // 只有在"输入框为空"或"内容还是上一个标签生成的"时才替换；
    // 用户自己写的原话永远不覆盖
    var generated = !prompt || prompt === this.data.tagText;
    if (!generated) {
      // 用户已经写了自己的话：不覆盖，也不高亮（避免"高亮了但内容不是它"的错觉）
      my.showToast({ content: '保留你写的内容，标签不会覆盖', type: 'none' });
      return;
    }

    var next = TAG_PHRASES[tag] || tag;
    this.setData({ activeTag: tag, prompt: next, tagText: next });
  },

  onBudgetTap(e) {
    this.setData({ budget: e.currentTarget.dataset.value });
  },

  onStart() {
    if (!tap.allow(this, 'start')) return;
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
    if (!tap.allow(this, 'mine')) return;
    my.navigateTo({ url: '/pages/mine/mine' });
  }
});
