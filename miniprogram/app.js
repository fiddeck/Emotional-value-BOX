// 心屿盲盒 · 小程序入口
var config = require('./config.js');
var profile = require('./utils/profile.js');

App({
  globalData: {
    analysis: null,      // 最近一次情绪分析结果（跨页面传递）
    profile: null,       // 本地用户偏好
    config: {
      // 线上以 config.js 为准，用户端不暴露任何服务地址/密钥
      backendUrl: config.DEFAULT_BACKEND_URL || '',
      model: config.MODEL || 'qwen3.6-flash',
      debug: !!config.DEBUG,
      enableAlipayProfile: !!config.ENABLE_ALIPAY_PROFILE
    }
  },

  onLaunch() {
    var stored = null;
    try {
      stored = my.getStorageSync({ key: 'profile' }).data;
    } catch (e) {
      stored = null;
    }
    this.globalData.profile = stored || { nickname: '你', budget: 60, history: [] };

    // 首次启动记录注册时间，用于「已经撑过 N 个夜晚」
    profile.ensureRegistered();

    // 仅开发模式（config.DEBUG 或连点版本号开启过）才用本地地址覆盖 config.js
    var devFlag = false;
    try {
      devFlag = !!my.getStorageSync({ key: 'devMode' }).data;
    } catch (e) {
      devFlag = false;
    }
    if (this.globalData.config.debug || devFlag) {
      var savedUrl = null;
      try {
        savedUrl = my.getStorageSync({ key: 'backendUrl' }).data;
      } catch (e) {
        savedUrl = null;
      }
      if (savedUrl) this.globalData.config.backendUrl = savedUrl;
      var savedModel = null;
      try {
        savedModel = my.getStorageSync({ key: 'model' }).data;
      } catch (e) {
        savedModel = null;
      }
      if (savedModel) this.globalData.config.model = savedModel;
    }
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
