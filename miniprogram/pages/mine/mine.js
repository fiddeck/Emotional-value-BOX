var store = require('../../utils/store.js');
var profile = require('../../utils/profile.js');
var custom = require('../../utils/custom.js');
var tap = require('../../utils/tap.js');

Page({
  data: {
    stats: { total: 0, saved: 0, counts: {} },
    nights: 0,
    slogan: '从今天开始，慢慢来',
    history: [],
    favorites: [],
    favExpanded: true,
    customItems: [],
    nickname: '你',
    avatarText: '你',
    avatarUrl: '',
    editingName: false,
    nameDraft: '',
    backendUrl: '',
    editingBackend: false
  },

  onShow() {
    this.refresh();
    var app = getApp();
    var cfg = app.globalData.config || {};
    this.setData({ backendUrl: cfg.backendUrl || '' });
  },

  refresh() {
    var p = profile.load();
    this.setData({
      stats: store.stats(),
      history: store.history(),
      favorites: store.favorites(),
      customItems: custom.load(),
      nickname: p.nickname,
      avatarText: p.avatarText,
      avatarUrl: p.avatarUrl,
      nights: profile.nights(),
      slogan: profile.nights() > 0
        ? '你已经好好撑过了 ' + profile.nights() + ' 个夜晚'
        : '从今天开始，慢慢来'
    });
  },

  // ---------- 昵称 ----------
  editName() {
    if (!tap.allow(this, 'editName')) return;
    this.setData({ editingName: true, nameDraft: this.data.nickname });
  },

  onNameInput(e) {
    this.setData({ nameDraft: e.detail.value });
  },

  saveName() {
    if (!tap.allow(this, 'saveName')) return;
    var name = (this.data.nameDraft || '').trim();
    if (!name) {
      my.showToast({ content: '昵称不能为空', type: 'none' });
      return;
    }
    var p = profile.save({ nickname: name });
    this.setData({
      editingName: false, nickname: p.nickname,
      avatarText: p.avatarText, avatarUrl: p.avatarUrl
    });
    my.showToast({ content: '已保存', type: 'none' });
  },

  cancelName() {
    this.setData({ editingName: false });
  },

  // ---------- 支付宝资料（预留） ----------
  syncAlipay() {
    if (!tap.allow(this, 'sync')) return;
    var self = this;
    profile.syncFromAlipay().then(function (p) {
      if (!p) {
        my.showToast({ content: '支付宝授权未开通，先用手动昵称', type: 'none' });
        return;
      }
      self.setData({ nickname: p.nickname, avatarText: p.avatarText, avatarUrl: p.avatarUrl });
      my.showToast({ content: '已同步支付宝昵称', type: 'none' });
    });
  },

  // ---------- 收藏 ----------
  toggleFav() {
    if (!tap.allow(this, 'toggleFav')) return;
    this.setData({ favExpanded: !this.data.favExpanded });
  },

  removeCustom(e) {
    if (!tap.allow(this, 'removeCustom')) return;
    var id = e.currentTarget.dataset.id;
    var list = custom.remove(id);
    this.setData({ customItems: list });
    my.showToast({ content: '已删除这条定制', type: 'none' });
  },

  removeFav(e) {
    if (!tap.allow(this, 'removeFav')) return;
    var id = e.currentTarget.dataset.id;
    var list = store.removeFavorite(id);
    this.setData({ favorites: list, stats: store.stats() });
    my.showToast({ content: '已移出收藏', type: 'none' });
  },

  goDetail(e) {
    if (!tap.allow(this, 'detail')) return;
    var id = e.currentTarget.dataset.id;
    getApp().globalData.selectedId = id;
    my.navigateTo({ url: '/pages/detail/detail?id=' + id });
  },

  // ---------- 后端 ----------
  onUrlInput(e) {
    this.setData({ backendUrl: e.detail.value });
  },

  saveUrl() {
    if (!tap.allow(this, 'saveUrl')) return;
    var url = (this.data.backendUrl || '').trim();
    getApp().globalData.config.backendUrl = url;
    store.write('backendUrl', url);
    this.setData({ editingBackend: false });
    my.showToast({ content: url ? '已连接千问后端' : '已切回离线模式', type: 'none' });
  },

  toggleEdit() {
    this.setData({ editingBackend: !this.data.editingBackend });
  },

  clearData() {
    if (!tap.allow(this, 'clear')) return;
    var self = this;
    my.confirm({
      title: '清空记录',
      content: '情绪记录、收藏会清空，陪伴天数也会从今天重新计算，确定吗？',
      confirmButtonText: '清空',
      cancelButtonText: '再想想',
      success: function (res) {
        if (!res.confirm) return;
        store.write('history', []);
        store.write('favorites', []);
        store.clearOrders();
        profile.resetRegistration();      // 陪伴天数归 0，从今天重新算
        self.setData({ nights: 0, slogan: '从今天开始，慢慢来' });
        // 不清空千问定制库：那是攒下来的个人方案，清掉可惜

        self.refresh();
      }
    });
  },

  goIndex() {
    if (!tap.allow(this, 'goIndex')) return;
    my.reLaunch({ url: '/pages/index/index' });
  }
});
