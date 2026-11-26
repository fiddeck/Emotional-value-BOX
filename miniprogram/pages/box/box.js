var api = require('../../utils/api.js');
var tap = require('../../utils/tap.js');

Page({
  data: {
    result: null,
    status: 'closed',   // closed | shaking | opened
    picked: null
  },

  onLoad() {
    var result = getApp().globalData.analysis;
    if (!result || (result.emotion && result.emotion.crisis)) {
      my.showToast({ content: '先去说说你的心情吧', type: 'none' });
      setTimeout(function () { my.navigateBack(); }, 1200);
      return;
    }
    this.setData({ result: result });
  },

  onOpen() {
    if (!tap.allow(this, 'open')) return;
    if (this.data.status !== 'closed') return;
    var self = this;
    this.setData({ status: 'shaking' });
    try { my.vibrateShort(); } catch (e) {}
    setTimeout(function () {
      var picked = api.drawBox(self.data.result);
      self.setData({ picked: picked, status: 'opened' });
      if (!picked) my.showToast({ content: '这次没抽到，再来一次', type: 'none' });
    }, 1000);
  },

  onAgain() {
    if (!tap.allow(this, 'again')) return;
    this.setData({ status: 'closed', picked: null });
  },

  goDetail() {
    if (!tap.allow(this, 'detail')) return;
    var p = this.data.picked;
    if (!p) return;
    getApp().globalData.selectedId = p.item.id;
    my.navigateTo({ url: '/pages/detail/detail?id=' + p.item.id });
  },

  onShare() {
    if (!tap.allow(this, 'share')) return;
    if (typeof my.showSharePanel !== 'function') {
      my.showToast({ content: '当前版本不支持分享', type: 'none' });
      return;
    }
    my.showSharePanel();
  },

  // 分享面板的卡片内容（my.showSharePanel 会读这个函数）
  onShareAppMessage() {
    var p = this.data.picked;
    return {
      title: p ? '我抽到了「' + p.item.name + '」' : '心屿盲盒 · 先接住情绪，再给一个小惊喜',
      desc: '情绪价值消费盲盒，抽一个今晚的小惊喜',
      path: '/pages/index/index'
    };
  },

  goMine() {
    if (!tap.allow(this, 'mine')) return;
    my.navigateTo({ url: '/pages/mine/mine' });
  }
});
