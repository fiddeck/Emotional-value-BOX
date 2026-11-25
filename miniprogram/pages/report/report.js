var COPY = require('../../utils/data.js').COPY;
var api = require('../../utils/api.js');
var tap = require('../../utils/tap.js');

Page({
  data: {
    result: null,
    dots: [1, 2, 3, 4, 5],
    crisis: false,
    shuffling: false,
    hotlines: COPY.HOTLINES
  },

  onLoad(query) {
    var app = getApp();
    var result = app.globalData.analysis;
    var crisis = !!(query && query.crisis) ||
                 !result ||
                 (result.emotion && result.emotion.crisis);
    this.setData({
      result: result,
      crisis: crisis,
      hotlines: (result && result.support && result.support.hotlines) || COPY.HOTLINES
    });
  },

  // 换一批：排除当前 3 个，带上换批次序号，模型会给出另一组方案与理由
  onShuffle() {
    if (!tap.allow(this, 'shuffle')) return;
    var r = this.data.result;
    if (!r || this.data.shuffling) return;
    var self = this;
    var ids = (r.candidates || []).map(function (c) { return c.id; });
    this.setData({ shuffling: true });
    api.analyze(r.prompt, {
      budget: r.budget,
      exclude: ids,
      nonce: Date.now()
    }).then(function (res) {
      if (res.intent === 'vent') {
        getApp().globalData.analysis = res;
        self.setData({ result: res, shuffling: false });
      } else {
        self.setData({ shuffling: false });
      }
    });
  },

  goBox() {
    if (!tap.allow(this, 'box')) return;
    my.navigateTo({ url: '/pages/box/box' });
  },

  goDetail(e) {
    if (!tap.allow(this, 'detail')) return;
    var id = e.currentTarget.dataset.id;
    getApp().globalData.selectedId = id;
    my.navigateTo({ url: '/pages/detail/detail?id=' + id });
  },

  callHotline(e) {
    if (!tap.allow(this, 'call')) return;
    var number = e.currentTarget.dataset.number;
    my.makePhoneCall({ number: number });
  },

  goBack() {
    if (!tap.allow(this, 'back')) return;
    my.navigateBack();
  }
});
