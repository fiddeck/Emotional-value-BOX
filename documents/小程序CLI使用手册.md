# 小程序 CLI 使用手册
> 面向 AI 开发者的命令行小程序研发工具。通过 MCP 工具链，在终端或 AI 助手中完成小程序的创建、开发、提审、上架全流程。
>

## 产品简介
小程序 CLI 是面向支付宝小程序研发的命令行工具，主要适用于以下场景：

+ **AI Native 开发**：在 AI 编程助手中通过自然语言驱动小程序全生命周期
+ **轻量研发**：无需打开 IDE，几条命令即可完成小程序创建到上架
+ **持续集成/交付**：在 CI/CD 流水线中自动化小程序构建与发布

## 能力概览
CLI 提供小程序全生命周期的 47 个操作工具，覆盖以下能力域：

| 能力域 | 说明 | 典型操作 |
| --- | --- | --- |
| 账号管理 | 查看名下小程序，了解应用详情 | `app ls` / `app detail` |
| 应用创建 | 快速注册新小程序 | `app create` |
| 信息配置 | 设置名称、logo、简介、类目等基础信息 | `info set` / `category ls` |
| 接口加签 | 配置 API 调用所需的密钥与签名 | `keysign` |
| 代码开发 | 上传构建、管理版本 | `upload` / `build status` |
| 体验预览 | 创建体验版供扫码预览 | `experience create` |
| 隐私合规 | 激活隐私政策，配置域名白名单 | `privacy` / `safedomain` |
| 提审发布 | 提交审核、灰度发布、正式上架 | `audit submit` / `publish` |
| 版本管理 | 查看、下载、删除开发版本 | `version ls` / `version delete` |
| 应用下线 | 下架、回滚或删除应用 | `version offline` / `version rollback` |
| 备案管理 | 提交备案、查看备案状态 | `icp submit` / `icp status` |
| 产品订购 | 查看和订购可调用产品（API 能力） | `product catalog` / `product ls` / `ability order` |
| 插件订阅 | 查看和订阅插件 | `plugin self` / `plugin other` / `plugin subscribe` |
| 成员管理 | 邀请成员、移除成员 | `member invite` / `member list` |


## 典型工作流
### 新建一个小程序并上架
```plain
1. app create --name "我的小程序"          → 创建小程序，获得 appId
2. category ls                             → 查看可选类目
3. info set --name "正式名称" --categoryIds "XS1014_XS2116"  → 完善基础信息
4. keysign                                 → 配置接口加签（需手机扫码核身）
5. upload --version 0.0.1 --url <包地址>   → 上传代码构建
6. build status --version 0.0.1            → 确认构建完成
7. experience create --version 0.0.1       → 生成体验版二维码，扫码预览
8. privacy create                          → 激活隐私政策
9. audit submit --version 0.0.1            → 提交审核
10. audit status --version 0.0.1           → 等待审核通过
11. icp submit                             → 提交备案（如需）
12. icp status                             → 确认备案完成
13. publish online --version 0.0.1         → 正式上架
```

### 给已有小程序订购一个插件
```plain
1. plugin other --keyword "卡包"           → 搜索插件市场
2. plugin subscribe --pluginId 2021001107697072  → 订阅选中插件
3. plugin ls                               → 确认已订购
```

### 给已有小程序订购一个 API 能力产品
```plain
1. product catalog                         → 查看产品类目（支付/私域/公域等）
2. product ls                              → 查看可用产品列表
3. product detail --code I1080300001000143118  → 查看产品详情含权限
4. ability order --abilityCode ABILITY_X   → 订购产品
```

### 已有小程序发布新版本
```plain
1. upload --version 0.0.2 --url <新包地址>  → 上传新版本
2. audit submit --version 0.0.2             → 提审新版本
3. publish online --version 0.0.2           → 正式上架
```

### 恢复开发（换个终端继续工作）
```plain
1. app ls                                   → 列出名下所有小程序
2. app detail --app-id <appId>              → 查看完整详情
3. 根据当前状态继续后续步骤                  → 开发/提审/上架
```

## 注意事项
### 操作安全
以下操作为**不可逆操作**，执行前会提示确认：

+ 正式上架 — 全量用户可访问
+ 灰度上架 — 比例只升不降，上限 50%
+ 下架版本 — 不可恢复
+ 版本回滚 — 线上版本切换
+ 删除小程序 — 实例删除不可恢复
+ 删除开发版本 — 构建产物丢失
+ 撤销备案 — 需重新提交

### 备案与上架
+ 已备案的小程序可正常上架，无访问限制
+ 未备案或备案审核中的小程序可以上架，但受限（50 人/天访问限制）
+ 提审结果中会明确提示备案受限情况

### 版本与审核
+ 同一时刻只能有一个审核中的版本
+ 同一时刻只能有一个灰度版本
+ 修改基础信息后不会立即生效，需等审核通过

### 授权要求
+ 写操作（创建/加签/上传/提审/上架等）需要 `miniapp:all` scope 授权
+ 首次使用时会引导扫码授权

## 技术支持
遇到问题可前往【支付宝开发者社区】提问或搜索钉群 `35669975` 咨询。

