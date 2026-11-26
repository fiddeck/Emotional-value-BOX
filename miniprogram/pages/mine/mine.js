var store = require('../../utils/store.js');
var profile = require('../../utils/profile.js');
var custom = require('../../utils/custom.js');
var tap = require('../../utils/tap.js');
var appConfig = require('../../config.js');

var MODELS = [
  'qwen3.6-flash', 'qwen3.6-plus', 'qwen3.7-plus',
  'qwen3.7-max', 'deepseek-v4-flash', 'deepseek-v4-pro'
];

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
    model: 'qwen3.6-flash',
    models: MODELS,
    devMode: false,
    devTaps: 0,
    enableAlipayProfile: false,
    version: appConfig.VERSION || '1.0.0'
  },

  onShow() {
    this.refresh();
    var cfg = getApp().globalData.config || {};
    this.setData({
      backendUrl: cfg.backendUrl || '',
      model: cfg.model || 'qwen3.6-flash',
      devMode: !!cfg.debug || this.data.devMode,
      enableAlipayProfile: !!cfg.enableAlipayProfile
    });
  },

  refresh() {
    var p = profile.load();
    var n = profile.nights();
    this.setData({
      stats: store.stats(),
      history: store.history(),
      favorites: store.favorites(),
      customItems: custom.load(),
      nickname: p.nickname,
      avatarText: p.avatarText,
      avatarUrl: p.avatarUrl,
      nights: n,
      slogan: n > 0 ? '你已经好好撑过了 ' + n + ' 个夜晚' : '从今天开始，慢慢来'
    });
  },

  // ---------- 隐藏的开发者入口：连点版本号 7 次 ----------
  onVersionTap() {
    var now = Date.now();
    var count = this.data.devTaps || 0;
    if (now - (this.data.lastDevTap || 0) > 3000) count = 0;
    count += 1;
    if (count >= 7) {
      this.setData({ devMode: !this.data.devMode, devTaps: 0, lastDevTap: now });
      store.write('devMode', this.data.devMode);   // 记住开关，方便真机重复联调
      my.showToast({
        content: this.data.devMode ? '开发者设置已开启' : '开发者设置已关闭',
        type: 'none'
      });
      return;
    }
    this.setData({ devTaps: count, lastDevTap: now });
  },

  onModelTap(e) {
    var model = e.currentTarget.dataset.model;
    this.setData({ model: model });
    getApp().globalData.config.model = model;
  },

  exitDevMode() {
    this.setData({ devMode: false });
  },

  onUrlInput(e) {
    this.setData({ backendUrl: e.detail.value });
  },

  saveUrl() {
    if (!tap.allow(this, 'saveUrl')) return;
    var url = (this.data.backendUrl || '').trim();
    var app = getApp();
    app.globalData.config.backendUrl = url;
    app.globalData.config.model = this.data.model;
    // 只在开发者面板里保存，普通用户不会经过这里
    store.write('backendUrl', url);
    store.write('model', this.data.model);
    my.showToast({ content: url ? '已连接千问后端' : '已切回离线模式', type: 'none' });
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
    // 只控制列表展开/收起，本地状态切换，不需要 2 秒节流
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
        profile.resetRegistration();
        self.setData({ nights: 0, slogan: '从今天开始，慢慢来' });
        self.refresh();
      }
    });
  },

  goIndex() {
    if (!tap.allow(this, 'goIndex')) return;
    my.reLaunch({ url: '/pages/index/index' });
  }
});
