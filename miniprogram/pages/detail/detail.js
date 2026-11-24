var sel = require('../../utils/select.js');
var store = require('../../utils/store.js');

Page({
  data: {
    item: null,
    faved: false
  },

  onLoad(query) {
    var app = getApp();
    var id = (query && query.id) || (app.globalData && app.globalData.selectedId);
    var item = id ? sel.byId(id) : null;
    if (!item) {
      my.showToast({ content: '方案不存在', type: 'none' });
      return;
    }
    var favs = store.favorites();
    var faved = favs.some(function (f) { return f.id === item.id; });
    this.setData({ item: item, faved: faved });
  },

  onFav() {
    var item = this.data.item;
    if (!item) return;
    var added = store.toggleFavorite(item);
    this.setData({ faved: added });
    my.showToast({ content: added ? '已收藏到我的盲盒' : '已取消收藏', type: 'none' });
  },

  onOrder() {
    // 演示版本：不接入真实交易链路，避免产生真实订单与支付
    my.alert({
      title: '演示版本',
      content: '这是作品演示环境，不会产生真实订单与支付。正式版本会跳转支付宝收银台。',
      buttonText: '知道了'
    });
  }
});
