# 模型代理后端

小程序端不接触 API Key。这里把"用户原话 + 规则候选池"转给千问模型，
拿回**情绪判断、方案挑选与理由、共情话术**。

安全边界：
- 模型只能从传入的候选 id 里选，服务端与客户端**各校验一次**，编造的 id 永不生效；
- 候选池由规则按情绪等级与预算生成，模型无法推荐池外或超预算的东西；
- 这个服务挂了，小程序自动退回规则排序与模板话术，功能不中断。

## 启动

```bash
export DASHSCOPE_API_KEY=sk-xxx
export OPENAI_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
node server.js          # 默认监听 :8787
```

## 接口

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | /health | 健康检查 |
| POST | /api/decide | 入参 `{prompt, emotion_label, level, intensity, budget, candidates[]}`，返回 `{ok, empathy, advice, courage_line, picks[{id, reason}]}` |

## 部署

任意支持 Node 18+ 的容器 / 函数计算均可。部署后把地址写进 `miniprogram/config.js` 的
`DEFAULT_BACKEND_URL`（如 `https://your-domain.com`）再打包，小程序即切换为模型模式。

**用户端不提供任何地址或密钥输入框**；真机联调时连点「我的」页版本号 7 次，可打开隐藏的开发者面板。
