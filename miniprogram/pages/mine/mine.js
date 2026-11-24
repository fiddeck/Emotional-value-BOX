var store = require('../../utils/store.js');
var app = getApp();

Page({
  data: {
    stats: { total: 0, saved: 0, counts: {} },
    history: [],
    favorites: [],
    backendUrl: '',
    editing: false
  },

  onShow() {
    this.refresh();
    var cfg = app.globalData.config || {};
    this.setData({ backendUrl: cfg.backendUrl || '' });
  },

  refresh() {
    this.setData({
      stats: store.stats(),
      history: store.history(),
      favorites: store.favorites()
    });
  },

  onUrlInput(e) {
    this.setData({ backendUrl: e.detail.value });
  },

  saveUrl() {
    var url = (this.data.backendUrl || '').trim();
    app.globalData.config.backendUrl = url;
    store.write('backendUrl', url);     // 记住，下次打开自动生效
    this.setData({ editing: false });
    my.showToast({ content: url ? '已连接千问后端' : '已切回离线模式', type: 'none' });
  },

  toggleEdit() {
    this.setData({ editing: !this.data.editing });
  },

  goDetail(e) {
    my.navigateTo({ url: '/pages/detail/detail?id=' + e.currentTarget.dataset.id });
  },

  clearData() {
    var self = this;
    my.confirm({
      title: '清空记录',
      content: '本地的情绪记录与收藏会一起清空，确定吗？',
      confirmButtonText: '清空',
      cancelButtonText: '再想想',
      success: function (res) {
        if (!res.confirm) return;
        store.write('history', []);
        store.write('favorites', []);
        self.refresh();
      }
    });
  },

  goIndex() {
    my.reLaunch({ url: '/pages/index/index' });
  }
});
