var api = require('../../utils/api.js');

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
    this.setData({ status: 'closed', picked: null });
  },

  goDetail() {
    var p = this.data.picked;
    if (!p) return;
    getApp().globalData.selectedId = p.item.id;
    my.navigateTo({ url: '/pages/detail/detail?id=' + p.item.id });
  },

  goMine() {
    my.navigateTo({ url: '/pages/mine/mine' });
  }
});
