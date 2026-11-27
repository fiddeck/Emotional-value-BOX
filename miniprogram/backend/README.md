# 模型代理后端

小程序端不放 API Key。这里把"用户原话 + 规则筛出来的候选池"转给千问，
拿回情绪判断、方案挑选与理由、共情话术。

几条边界：

- 模型只能从传进来的候选 id 里挑，服务端和客户端各校验一次，编造的 id 不生效；
- 候选池是规则按情绪档位和预算生成的，模型推不出池外或超预算的东西；
- 这个服务挂了，小程序自动退回规则排序和模板话术，功能不中断。

## 启动

```bash
export DASHSCOPE_API_KEY=sk-xxx
export OPENAI_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
node server.js          # 默认 8787
```

## 接口

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | /health | 健康检查 |
| POST | /api/decide | 入参 `{prompt, emotion_label, level, intensity, budget, candidates[]}`，返回 `{ok, empathy, advice, courage_line, picks[{id, reason}]}` |

## 部署

任何能跑 Node 18+ 的地方都行，容器或者函数计算都可以。
部署完把地址填进 `miniprogram/config.js` 的 `DEFAULT_BACKEND_URL`，重新打包，
小程序就切到模型模式。用户端没有任何地址或密钥输入框；
自己联调时在「我的」页连点版本号 7 次可以打开开发者面板。
