// 小程序配置：这些值在打包前改好，用户端不需要任何设置。
module.exports = {
  // 部署好 backend 后填这里，用户扫码即自动走千问；
  // 留空 = 纯离线规则模式（功能完整，只是话术用本地模板）。
  DEFAULT_BACKEND_URL: '',

  // 默认模型，必须在赛题白名单内；后端会再校验一次
  MODEL: 'qwen3.6-flash',

  // 开发模式：true 时「我的」页会出现隐藏的后端调试面板
  DEBUG: false,

  ENABLE_ALIPAY_PROFILE: false,

  APP_NAME: '心屿盲盒',
  VERSION: '0.0.3'
};
