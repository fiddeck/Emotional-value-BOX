# 心屿盲盒 · 情绪价值消费盲盒

支付宝智能体小程序 + 千问 AI 平台模型。用户倾诉情绪 → 系统判断等级 → 从本地库挑 3 个消费方案 →
抽一个盲盒 → 给出今晚能做的三步小仪式。高风险表达直接切危机干预，不做消费推荐。

> **发布状态**：已在支付宝上架，线上小程序版本 **0.0.1**；检测入口版本 **0.0.2**。
> 扫码/搜索入口见 [link.md](link.md) 与 `qrcode.png`。

## 目录

```
agent.zip
├── agent.json            # {"runtime":"python","version":"0.0.2"}
├── agent.py              # 独立功能检测主入口（--prompt / --version）
├── requirements.txt      # 依赖声明（纯标准库）
├── core/                 # 业务内核
│   ├── emotion.py        # 规则情绪引擎（含危机识别）
│   ├── catalog.py        # 方案库加载与筛选
│   ├── blindbox.py       # 盲盒加权抽取（可复现种子）
│   ├── llm.py            # 模型客户端（重试 / 端点降级 / 白名单）
│   └── business.py       # 一次完整业务编排
├── assets/
│   ├── catalog.json      # 59 个方案 / 4 个价位档 + 15 条彩蛋
│   └── samples.json      # 回归样例
└── miniprogram/          # 完整支付宝小程序工程
    ├── app.js / app.json / app.acss / mini.project.json
    ├── pages/            # index chat report box detail mine
    ├── utils/            # emotion select api store custom tap profile
    └── backend/          # 可选模型代理（零依赖 Node）
```

## 用支付宝小程序 IDE 打开

两种方式，任选其一：

1. **打开仓库根目录** `F:\代码库\Agent`：根目录的 `mini.project.json` 已配置
   `"miniprogramRoot": "miniprogram"`，IDE 会自动到 `miniprogram/` 下找 `app.json`。
2. **直接打开 `F:\代码库\Agent\miniprogram`**：这就是小程序工程根目录，最稳妥。

> 若 IDE 仍报 `ENOENT: app.json`，说明它缓存了旧的项目配置：用「文件 → 打开项目」
> 重新选择 `miniprogram` 目录即可，不要选仓库根目录。

## 本地运行检测入口

```bash
export DASHSCOPE_API_KEY=sk-xxx
export OPENAI_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
python agent.py --version
python agent.py --prompt "今天被领导当众批评了，觉得自己特别没用"
```

没有 Key 也能跑：模型不可用时自动降级为本地规则引擎，结果里会标记 `degraded: true`。

不确定环境里的地址能不能通？先自检：

```bash
python agent.py --selfcheck
# 打印环境变量状态（Key 只显示长度）、推导出的端点、每个端点的 HTTP 状态与耗时
# 退出码：0 至少一个端点可用；2 缺少 API Key；1 端点全部不可用
```

本地自测（PowerShell）需要自己设这三个变量，赛题检测环境由平台预置、无需设置：

```powershell
$env:DASHSCOPE_API_KEY="sk-xxxx"
$env:OPENAI_BASE_URL="https://dashscope.aliyuncs.com/compatible-mode/v1"
$env:DASHSCOPE_BASE_URL="https://dashscope.aliyuncs.com/api/v1"
python agent.py --selfcheck
```

代码里不读 .env、不读配置文件，只从进程环境变量取——这是赛题的硬性要求。

端点推导规则（按优先级，去重后逐个尝试）：

1. `OPENAI_BASE_URL + /chat/completions`（OpenAI 兼容，最常用）
2. `OPENAI_BASE_URL 的 origin + /api/v1/services/aigc/text-generation/generation`（同主机原生）
3. `DASHSCOPE_BASE_URL 的 origin + /compatible-mode/v1/chat/completions`（官方兼容地址）
4. `DASHSCOPE_BASE_URL + /services/aigc/text-generation/generation`（原生）
5. `DASHSCOPE_BASE_URL + /chat/completions`（网关兜底）

400/404/405/415/422 视为端点形态不匹配自动换下一个；401/403 直接报鉴权错误。
测试见 `python tools/test_endpoints.py`。

## 开发与自测

```bash
python tools/mock_llm_server.py 18089      # 本地 mock 模型（另开终端）
OPENAI_BASE_URL=http://127.0.0.1:18089/v1 DASHSCOPE_API_KEY=mock \
  python tools/selftest.py                 # 检测入口回归（10 条）
python tools/check_miniprogram.py          # 小程序静态检查
python tools/verify_delivery.py             # 交付物终检（按 需求.txt 逐条核对 dist/）
node tools/check_mp_logic.js               # 小程序业务逻辑回归（与 Python 同源）
python tools/gen_mp_data.py                # 改完词表/方案库后重新生成小程序 data.js
```

## 打包

```bash
python build.py                # 产出 dist/agent.zip 与 dist/product.zip，并校验结构与体积
python tools/verify_delivery.py  # 解压后按赛题契约实跑检测入口，核对五个交付件
```

## 设计取舍

- **离线也不重复**：59 个方案 + 15 条彩蛋 + 每种情绪 3 套话术，候选在加权窗口内随机抽，
  盲盒按"第几次抽"换种子并排除刚抽到的一个——没有模型时也有变化。
- **模型决策、规则把关**：千问负责语义情绪判断、从候选池挑 3 个方案并写理由、生成共情话术；
  规则负责危机识别、等级阈值、预算过滤、候选池生成，以及校验模型给的 `picks`（id 白名单）。
  模型限流、返回空或编造 id 时自动退回规则排序，业务仍然完整——这一点对检测环境尤其重要。
- **每条指令都真实调用千问**：倾诉/定制/抽盒走完整的选品链路；帮助、历史查询、危机干预也各发一次
  轻量模型调用（写摘要或挽留话术），不存在"纯本地返回"的路径——检测报告里的"API 调用记录"因此对任何 prompt 都成立。
- **小程序不带 Key**：模型调用只在可选后端 `miniprogram/backend/` 发生；后端挂掉小程序自动降级。
- **危机优先**：自伤/自杀表达由规则强制接管，不进入消费链路，也不会被模型改写。
