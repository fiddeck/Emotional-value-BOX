var sel = require('../../utils/select.js');
var store = require('../../utils/store.js');
var custom = require('../../utils/custom.js');
var tap = require('../../utils/tap.js');

Page({
  data: {
    item: null,
    faved: false,
    ordered: false
  },

  onLoad(query) {
    var app = getApp();
    var id = (query && query.id) || (app.globalData && app.globalData.selectedId);
    var item = id ? sel.byId(id) : null;
    if (!item && id) {
      // 千问定制的条目不在预设库里，从本地定制库取
      var mine = custom.load();
      for (var i = 0; i < mine.length; i++) {
        if (mine[i].id === id) { item = custom.brief(mine[i]); break; }
      }
    }
    if (!item && id) {
      // 本地组合（local-xxx）只存在于本次分析结果里
      var last = (app.globalData && app.globalData.lastCandidates) || [];
      for (var k = 0; k < last.length; k++) {
        if (last[k].id === id) { item = last[k]; break; }
      }
    }
    if (!item) {
      my.showToast({ content: '方案不存在', type: 'none' });
      return;
    }
    var favs = store.favorites();
    var faved = favs.some(function (f) { return f.id === item.id; });
    var ordered = store.orders().some(function (o) { return o.id === item.id; });
    this.setData({ item: item, faved: faved, ordered: ordered });
  },

  onFav() {
    // 收藏/取消收藏是随时可点的轻操作，不做 2 秒节流
    var item = this.data.item;
    if (!item) return;
    var added = store.toggleFavorite(item);
    this.setData({ faved: added });
    my.showToast({ content: added ? '已收藏到我的盲盒' : '已取消收藏', type: 'none' });
  },

  onOrder() {
    if (!tap.allow(this, 'order')) return;
    var item = this.data.item;
    if (!item) return;
    if (this.data.ordered) {
      my.showToast({ content: '这个方案已经下过单了', type: 'none' });
      return;
    }
    // 点「去下单」才计入「为情绪花的钱」
    store.addOrder(item);
    this.setData({ ordered: true });
    // 演示版本不接入真实交易链路，避免产生真实订单与支付
    my.alert({
      title: '已记入「为情绪花的钱」',
      content: '演示环境不会产生真实订单与支付。正式版本这里会跳转支付宝收银台。',
      buttonText: '知道了'
    });
  }
});
