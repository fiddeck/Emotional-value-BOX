// 心屿盲盒 · 小程序入口
var config = require('./config.js');

App({
  globalData: {
    analysis: null,      // 最近一次情绪分析结果（跨页面传递）
    profile: null,       // 本地用户偏好
    config: {
      // 优先级：用户在「我的」里填的地址 > config.js 里的默认地址 > 空（离线规则模式）
      backendUrl: config.DEFAULT_BACKEND_URL || ''
    }
  },

  onLaunch() {
    var stored = null;
    try {
      stored = my.getStorageSync({ key: 'profile' }).data;
    } catch (e) {
      stored = null;
    }
    this.globalData.profile = stored || { nickname: '朋友', budget: 60, history: [] };

    // 用户手动填过的后端地址优先
    var savedUrl = null;
    try {
      savedUrl = my.getStorageSync({ key: 'backendUrl' }).data;
    } catch (e) {
      savedUrl = null;
    }
    if (savedUrl) this.globalData.config.backendUrl = savedUrl;
  },

  saveProfile(profile) {
    this.globalData.profile = profile;
    try {
      my.setStorageSync({ key: 'profile', data: profile });
    } catch (e) {
      // 存储失败不阻塞主流程
    }
  }
});
