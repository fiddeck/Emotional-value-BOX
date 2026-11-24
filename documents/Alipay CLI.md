AlipayCLI 是面向开发者的支付宝命令行工具，可在终端中管理小程序、创建测试沙箱、上传业务文件，并调用平台开放的 MCP 工具。支持直接使用，也可结合脚本或 AI Agent 完成重复性操作。

## 能做什么
+ **管理小程序**：创建和查询小程序，维护基础信息和域名白名单，完成构建上传、体验版管理、提审、发布及版本管理。类目、隐私政策和应用公钥等配置，可按命令提示进入相应页面完成。
+ **调用 MCP 工具**：查询服务提供的工具和参数，通过统一命令调用。
+ **使用测试沙箱**：创建测试沙箱，获取测试账号、应用、密钥和认领链接。
+ **接入脚本与 AI Agent**：支持 JSON 格式输出、请求预览和关键操作确认，便于接入脚本与 AI Agent；登录授权由用户在授权页面完成。
+ **补全与排障**：通过 Tab 补全命令和参数，查看中英文帮助，检查网络和登录状态。

## 安装
支持 macOS、Linux 的 x64 / ARM64，以及 Windows x64。使用安装脚本即可，无需安装 Go 或 Node.js。

### macOS / Linux
安装最新正式版：

```bash
curl -fsSL https://opengw.alipay.com/alipaycli/install | bash
```

默认安装到 `~/.local/bin`。安装完成后重新打开终端，执行：

```bash
alipay-cli version
alipay-cli --help
```

### Windows PowerShell
在 PowerShell 5.1 或以上版本中执行：

```powershell
irm https://opengw.alipay.com/alipaycli/install_ps1 | iex
```

默认安装到 `%LOCALAPPDATA%\Programs\alipay-cli`。安装完成后重新打开终端，再执行 `alipay-cli version` 验证。

### 升级
```bash
alipay-cli upgrade
```

检查正式版更新，并按提示升级。

## 快速开始
### 1. 登录并授权
```bash
alipay-cli auth login
```

按终端提示打开授权页面，完成确认后返回终端。查看当前登录状态：

```bash
alipay-cli auth status
```

接口提示缺少权限时，按提示追加授权：

```bash
alipay-cli auth grant --scope "<所需权限>"
```

可用服务、应用和操作范围取决于账号权限及平台开放范围。

### 2. 查询名下小程序
```bash
alipay-cli miniapp list
alipay-cli miniapp get --app-id "<APP_ID>"
```

`<APP_ID>`、`<PACKAGE_ID>` 等为占位符，执行前替换为自己的应用或任务标识。

### 3. 先预览，再执行
为小程序、沙箱和 MCP 指令添加 `--dry-run`，可查看将要发送的请求。例如：

```bash
alipay-cli miniapp create --name "示例小程序" --dry-run
```

确认参数后，去掉 `--dry-run` 执行：

```bash
alipay-cli miniapp create --name "示例小程序"
```

## 小程序开发与发布
常见流程：选择或创建应用 → 配置 → 本地开发 → 上传构建 → 体验验证 → 提审 → 发布。

AlipayCLI 负责平台侧管理和交付；小程序源码可使用你熟悉的开发工具编写，按平台项目规范组织。

### 修改基础信息
推荐使用增量更新，保留未传入的字段：

```bash
alipay-cli miniapp info update --app-id "<APP_ID>" --incremental true --summary "小程序简介"
```

`--incremental false` 或省略该参数时为全量更新，未传字段可能被清空。

### 上传源码并查询构建状态
上传前需自行准备源码 ZIP。源码包应包含构建所需的项目配置、页面代码和资源文件，并保持文件之间的相对路径关系。原生小程序的源码目录示例如下：

```plain
app.js                  # 小程序逻辑
app.json                # 小程序配置，声明页面路径
app.acss                # 全局样式（可选）
pages/
  index/
    index.js            # 页面逻辑
    index.json          # 页面配置
    index.axml          # 页面结构
    index.acss          # 页面样式
```

上面展示的是源码结构；具体打包目录，以及依赖安装、编译等准备步骤，应按项目所用开发工具和构建配置确定。

`--package` 接收已经生成的本地 ZIP 文件路径，不会自动压缩目录。CLI 会上传文件并提交构建：

```bash
alipay-cli miniapp build upload --app-id "<APP_ID>" --build-mode SOURCE_AFTS --package "./miniapp-source.zip" --version "1.0.0"
```

保存返回的构建包 ID，再查询状态：

```bash
alipay-cli miniapp build status --app-id "<APP_ID>" --package-id "<PACKAGE_ID>" --version "1.0.0"
```

CLI 也支持模板构建和预打包产物构建，具体参数查看：

```bash
alipay-cli miniapp build upload --help
```

### 创建体验版
构建完成后创建体验版，再查询体验信息：

```bash
alipay-cli miniapp experience create --app-id "<APP_ID>" --version "1.0.0"
alipay-cli miniapp experience get --app-id "<APP_ID>" --version "1.0.0"
```

### 提交审核并发布
```bash
alipay-cli miniapp audit submit --app-id "<APP_ID>" --version "1.0.0"
alipay-cli miniapp audit status --app-id "<APP_ID>" --version "1.0.0"
```

审核通过，并满足平台发布条件后，发布指定版本：

```bash
alipay-cli miniapp publish --app-id "<APP_ID>" --version "1.0.0"
```

发布、灰度、取消灰度、下架、回滚和删除等关键操作可能影响应用状态，交互终端会要求输入 `yes` 确认。在已确认应用、版本和操作的脚本中，可显式添加 `--yes`：

```bash
alipay-cli miniapp publish --app-id "<APP_ID>" --version "1.0.0" --yes
```

构建提交、审核提交和正式上线是不同状态。保存返回的任务标识，使用状态或版本查询确认最终结果；超时后先查状态再决定后续操作。

### 更多管理指令
以下命令均以 `alipay-cli` 开头；使用 `--help` 查看必填参数和示例。

| 场景 | 命令 |
| --- | --- |
| 应用管理 | `miniapp create`、`miniapp list`、`miniapp get`、`miniapp delete` |
| 基础信息与改名额度 | `miniapp info update`、`miniapp name get-remaining` |
| 类目 | `miniapp category list`、`miniapp category get-requirements`、`miniapp category get-edit-url` |
| 域名白名单 | `miniapp domain add`、`miniapp domain list`、`miniapp domain remove` |
| 隐私政策 | `miniapp privacy get`、`miniapp privacy get-edit-url` |
| 应用公钥配置 | `miniapp key prepare` |
| 构建 | `miniapp build upload`、`miniapp build status` |
| 体验版 | `miniapp experience create`、`miniapp experience get`、`miniapp experience cancel` |
| 审核 | `miniapp audit submit`、`miniapp audit status` |
| 灰度与正式发布 | `miniapp gray publish`、`miniapp gray cancel`、`miniapp publish` |
| 版本管理 | `miniapp version list`、`miniapp version get`、`miniapp offline`、`miniapp rollback` |


类目、隐私政策和应用公钥配置中的部分指令返回操作页面或核身入口，按提示完成页面操作后查询确认结果。

## 免登录测试沙箱
无需登录即可创建测试沙箱：

```bash
# 网页 / 移动应用
alipay-cli sandbox create --app-type PUBLICAPP

# 小程序
alipay-cli sandbox create --app-type TINYAPP

# 所有应用类型
alipay-cli sandbox create --app-type all
```

终端会展示返回的沙箱信息、测试账号、应用、密钥和认领链接。JSON 输出保留原始结果：

```bash
alipay-cli sandbox create --app-type TINYAPP --json
```

## MCP 工具与文件上传
### 发现和调用 MCP 工具
先查看服务提供的工具、说明和参数：

```bash
alipay-cli mcp list miniapprelease --human
```

使用 `<服务名>.<工具名>` 调用工具。参数按工具返回的 schema 组织，例如：

```bash
alipay-cli mcp call miniapprelease.queryMiniAppDetail --data '{"request":{"appId":"<APP_ID>"}}' --json
```

上述 JSON 示例适用于 macOS / Linux。Windows PowerShell 5.1 的双引号需要额外转义：

```powershell
alipay-cli mcp call miniapprelease.queryMiniAppDetail --data '{\"request\":{\"appId\":\"<APP_ID>\"}}' --json
```

### 上传业务文件
```bash
alipay-cli file upload "./image.png" --scene "<业务场景>" --json
```

`--scene` 为业务接口约定的上传场景，上传后返回的文件 Key 可用于后续调用。小程序指令中的 `--logo` 和 `--package` 已包含文件上传步骤，可直接传入本地文件路径。

## AI Agent 集成
安装支付宝开放平台 Skill（`alipay-onboarding`）后，可以用自然语言告诉 AI Agent 要完成的任务。Skill 会根据任务引导 Agent 使用 AlipayCLI，并提示你补充所需信息、完成登录授权或页面操作。

### 安装开放平台 Skill
> **使用下文的小程序开发、阿宝供给等场景前，请先安装开放平台 Skill。** CLI 的 `--help` 提供命令与参数说明；Skill 提供复杂场景所需的操作流程、材料要求和结果判断规则，引导 Agent 串联多个步骤完成任务。
>

在支持 Skills 且能够执行终端命令的 AI Agent 中，发送下面这段话，让它按官方引导安装 `alipay-onboarding`：

> 在终端执行 `curl -fsSL --compressed "https://opengw.alipay.com/alipaycli/skill/alipay-onboarding/setup"` 获取支付宝开放平台 Skill 安装引导，并严格按照引导步骤完成安装。
>

安装完成后，在对话中明确说明“使用支付宝开放平台 Skill”，再描述业务目标即可。下文提供小程序开发和阿宝供给的提示词示例。

### CLI 与 AI Agent 集成
#### Agent 发起登录与查询授权结果
Agent 可通过非交互式模式发起登录，并向用户展示返回的授权链接。该模式不会阻塞等待授权，仍需用户打开授权页面完成确认：

```bash
alipay-cli auth login --non-interactive --json
```

用户完成授权后检查状态：

```bash
alipay-cli auth login --complete --json
```

`--complete` 每次只检查一次。初次返回 `already_logged_in` 时可继续操作；授权流程返回 `logged_in` 时表示登录完成；处于 `pending` 时按返回的 `interval` 再次检查。

#### JSON 输出与结果判断
需要程序解析结果时添加 `--json`：

```bash
alipay-cli auth status --json
alipay-cli miniapp list --json
```

认证等 CLI 指令使用 `success`、`data`、`error` 信封；MCP 和业务指令保留对应接口的结果结构。脚本应同时检查退出码和接口业务状态；对于异步任务，再查询最终状态。

常见参数错误示例：

```json
{
  "success": false,
  "error": {
    "code": "invalid_args",
    "message": "未知命令 \"upoad\" 属于 \"alipay-cli miniapp build\"",
    "action": "CHECK_USAGE"
  }
}
```

| 退出码 | 含义 |
| --- | --- |
| 0 | CLI 命令正常完成 |
| 1 | 一般错误 |
| 2 | 参数错误 |
| 3 | 认证或授权状态错误 |
| 4 | 权限错误 |
| 5 | 配置错误 |
| 6 | 接口错误 |
| 7 | I/O 错误 |


### 使用场景
以下提示词可直接复制到已安装开放平台 Skill 的 AI Agent 中。将示例名称、项目路径和应用 ID 替换为自己的信息；暂不清楚的信息，可以让 Agent 查询或引导填写。

#### 小程序开发场景
适合从零开发支付宝小程序，或继续管理已有项目。AI 编程助手负责理解需求、编写和修改源码，开放平台 Skill 引导完成应用创建、信息配置、上传构建、体验版、提审与发布等操作。

**从零开发并生成体验版**

> 请使用支付宝开放平台 Skill，帮我开发一个名为“周末去哪儿”的支付宝小程序，支持地点列表、详情和收藏。在当前项目目录中完成开发，再引导我创建小程序、补齐必要配置、上传构建并生成体验版。需要我提供的信息请明确列出，先做到可以扫码体验。
>

Agent 会结合需求和当前项目推进开发与交付，并在需要登录授权、填写资料或页面核身时提示你操作。体验版就绪后，可扫码验证功能。

**已有项目继续提审与发布**

> 请使用支付宝开放平台 Skill，检查 `<项目路径>` 中的支付宝小程序，应用 ID 为 `<APP_ID>`。先确认当前版本和配置，完成上传构建并生成体验版；我体验确认后，再继续提审。审核通过后，向我说明发布目标和影响，确认后再正式发布。
>

**查询已有小程序状态**

> 使用支付宝开放平台 Skill 和 AlipayCLI 查询我名下的支付宝小程序，找到“示例小程序”，查看它的版本和审核状态，并告诉我下一步需要做什么。
>

也可以直接提出单步需求，例如“只修改小程序简介”“为这个版本生成体验版”“查询审核进度”，并提供目标小程序名称或应用 ID。

#### 阿宝供给场景
适合将品牌服务制作成供支付宝阿宝调用的 Skill。安装到 AI Agent 的开放平台 Skill 会引导你选择行业模板、填写品牌配置、生成业务 Skill，并按需同步到 AI 能力中心、扫码预览和提交审核。这里生成的业务 Skill 是提供给阿宝使用的服务能力。

可从景区购票、茶饮取餐、快餐点单等场景发起，实际可选模板以 Agent 查询结果为准。使用前需具备对应场景的接入权限，并准备模板所需的品牌信息、小程序及已上线的 MCP 服务；缺少接入权限时，可按提示前往[申请页面](https://open.alipay.com/ai/ai-resource-center/beta-application)申请。

**为品牌创建阿宝 Skill**

> 请使用支付宝开放平台 Skill，帮“青山景区”创建一个用于阿宝的景区购票 Skill。先检查接入权限，列出可用工作空间和行业模板供我选择，再查询可关联的小程序和已上线的 MCP 服务。引导我补齐品牌配置并生成 Skill，确认后同步到 AI 能力中心，生成预览二维码供我体验。
>

不需要提前记住模板编码或接口参数，Agent 会查询可选项并说明需要填写的信息。若尚未具备所需 MCP 服务，应先按模板接入说明完成服务开发和上线，再继续生成。

**体验后继续提审**

> 刚才生成的“青山景区”阿宝购票 Skill 已完成扫码体验，请继续提交审核，并告诉我提交结果和当前审核状态。
>

**查询或更新已有供给**

> 请使用支付宝开放平台 Skill，查询“青山景区”阿宝购票 Skill 的当前状态和审核进度。
>

> 请使用支付宝开放平台 Skill，更新“青山景区”阿宝购票 Skill 的品牌配置。先展示现有配置和需要修改的内容，确认后更新，并生成新的预览二维码。
>

同步完成、预览可用、审核通过和阿宝可用是不同状态。Agent 应根据平台返回结果说明当前进度；提交审核后，可继续通过对话查询状态。

## Shell 补全
CLI 提供补全脚本。加载到当前 Shell 后，才能通过 Tab 补全命令和参数。

### Zsh
```plain
autoload -Uz compinit
compinit
source <(alipay-cli completion zsh)
```

长期使用时，将 `source <(alipay-cli completion zsh)` 放到 `~/.zshrc`，位于 `compinit` 或 Oh My Zsh 加载之后。

### Bash
```bash
source <(alipay-cli completion bash)
```

需要 Bash completion 环境；长期使用时，将该加载命令放到 `~/.bashrc`。

### Fish
```plain
alipay-cli completion fish | source
```

长期使用时，可保存为 Fish 补全文件：

```plain
mkdir -p ~/.config/fish/completions
alipay-cli completion fish > ~/.config/fish/completions/alipay-cli.fish
```

### PowerShell
```powershell
alipay-cli completion powershell | Out-String | Invoke-Expression
```

长期使用时，将该加载命令放到 PowerShell 的 `$PROFILE`。

## 帮助与排障
```bash
# 查看命令参数和示例
alipay-cli --help
alipay-cli miniapp --help
alipay-cli miniapp build upload --help

# 检查网络和认证状态
alipay-cli diagnose network
alipay-cli diagnose auth
alipay-cli diagnose all --json

# 英文帮助
alipay-cli --lang en --help

# 登出并清除当前登录
alipay-cli auth logout
```

| 问题 | 处理方式 |
| --- | --- |
| 安装后找不到命令 | 重新打开终端，检查安装目录是否在 PATH 中 |
| 安装后仍使用旧版本 | macOS / Linux 用 `command -v alipay-cli`，PowerShell 用 `Get-Command alipay-cli` 检查实际命中的程序 |
| Tab 只补文件和目录 | 按“Shell 补全”一节加载对应脚本 |
| 未登录或登录已过期 | 执行 `alipay-cli auth login` |
| 缺少业务权限 | 按错误提示执行 `alipay-cli auth grant --scope "<所需权限>"` |
| 应用无权限 | 确认当前登录账号具有目标应用的管理权限，并已完成所需业务授权 |
| 接口未配置或服务不可用 | 记录错误码和请求标识（如有），通过[开放平台社区](https://open.alipay.com/portal/forum)反馈 |
| 构建、审核或发布尚未完成 | 保存任务 / 应用标识，通过状态和版本指令继续查询 |


## 文档与交流
+ [支付宝开放平台](https://open.alipay.com/)
+ [小程序开发文档](https://opendocs.alipay.com/common/02aq4r.md)
+ [开放平台社区](https://open.alipay.com/portal/forum)

