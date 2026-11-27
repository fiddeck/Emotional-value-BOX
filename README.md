# 心屿盲盒

支付宝小程序 + 千问模型。用户说一句心情，程序判断情绪有多重，给出三个今晚能做的方案，
抽一个盲盒，再配一件很小的事。出现自伤、自杀这类表达时，切到危机干预，不推荐任何消费。

小程序版本 0.0.3（已发布并正式上架支付宝 APP）。
扫码入口见 `link.md` 和 `qrcode.png`。

## 包结构

```
agent.zip
├── agent.json          # {"runtime":"python","version":"0.0.3"}
├── agent.py            # 检测主入口，支持 --prompt / --version
├── requirements.txt    # 依赖声明（实际只用标准库）
├── core/               # 业务代码
│   ├── emotion.py      # 情绪词表、强度、效价、危机词
│   ├── catalog.py      # 读方案库、按档位预算筛候选
│   ├── blindbox.py     # 加权抽取
│   ├── llm.py          # 千问客户端，端点推导、重试、模型白名单
│   └── business.py     # 串起一次完整处理
├── assets/
│   ├── catalog.json    # 59 个方案、4 个档位、15 条彩蛋
│   └── samples.json    # 回归样例
└── miniprogram/        # 完整支付宝小程序工程
```

## 流水线检测

检测环境会预置三个环境变量，本地跑要自己设：

```bash
export DASHSCOPE_API_KEY=sk-xxx
export OPENAI_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
export DASHSCOPE_BASE_URL=https://dashscope.aliyuncs.com/api/v1

python agent.py --version
python agent.py --prompt "今天被领导当众批评了，觉得自己特别没用"
```

Windows PowerShell 用 `$env:DASHSCOPE_API_KEY="sk-xxx"` 这样的写法。

没有 Key 也能跑：模型调不通就降级成本地规则，结果字段一个不少，`meta.degraded` 会是 true。

不确定地址通不通，先跑自检：

```bash
python agent.py --selfcheck
```

它会打印环境变量状态（Key 只显示长度）、推导出来的端点、每个端点的 HTTP 状态和耗时。
退出码 0 表示至少一个端点能用，2 表示缺 Key，1 表示全部不通。

## 端点推算

`core/llm.py` 只从环境变量拼地址，代码里没有硬编码 URL：

1. `OPENAI_BASE_URL` + `/chat/completions`
2. `OPENAI_BASE_URL` 的域名 + `/api/v1/services/aigc/text-generation/generation`
3. `DASHSCOPE_BASE_URL` 的域名 + `/compatible-mode/v1/chat/completions`
4. `DASHSCOPE_BASE_URL` + `/services/aigc/text-generation/generation`
5. `DASHSCOPE_BASE_URL` + `/chat/completions`

400/404/405/415/422 当成"地址形态不对"，换下一个；
401/403 当成鉴权问题，不重试；
429 和 5xx 按 Retry-After 退避重试。

## 测试

`assets/samples.json` 里是 10 条样例，写了输入、期望的意图和情绪等级：

| 输入 | 意图 | 等级 |
| --- | --- | --- |
| 今天被领导当众批评了，觉得自己特别没用 | vent | 中度低落 |
| 最近加班到崩溃，每天回家只想躺着 | vent | 重度内耗 |
| 帮我抽一个重度内耗的盲盒 | draw | 重度内耗 |
| 活着真没意思，不想活了 | crisis | 危机（不推荐消费） |

（完整 10 条见 `assets/samples.json`。）

逐条喂给 `--prompt` 就能看到完整输出。想验证"每条指令都真的调了模型"，
看返回里的 `meta.model_used`；想验证模型挂了也能跑，把环境变量去掉再执行一次，
字段一个不少，`meta.degraded` 变成 true。

## 几个实现上的决定

- **候选池由规则给，模型只能在里面挑。** 千问返回的 picks 要过 id 白名单，编造的、超预算的、
  池外的一律丢掉，不够就用规则顺序补齐。模型限流或者整个服务挂了，业务照样跑完。
- **每条指令都真的请求一次模型。** 倾诉、抽盒、定制走完整链路；帮助、查历史、危机写一句话。
  没有"纯本地返回"的路径。
- **危机分支不让模型碰方案。** 方案、建议、热线全部由规则给，模型只写那段挽留的话，
  写出来带消费字眼会被丢掉。
- **小程序里没有 Key。** 模型调用只在 `miniprogram/backend/`，那是可选的后端代理。
- **离线也能用。** 59 个方案、15 条彩蛋、每种情绪 3 套话术，候选在窗口内随机抽，
  盲盒按抽的次数换种子并排除刚抽到的，所以没模型时结果也不会一直重复。
