# Claude 登录前的网络配置与验收

把下面对应的指令发给能操作这台电脑的 Agent。**Agent 配 Clash、做终端检查、排错。你确认浏览器和设备设置，最后在实际使用的设备上验收。** 电脑用 Clash Verge Rev，Android 手机用 Clash Meta。首次使用前核对 [Claude 支持的地区](https://www.anthropic.com/supported-countries)。

[首次配置](#第一次配置或新增设备) · [只更新订阅](#更新已有订阅) · [本人要做的设置](#本人要做的设置) · [网页验收](#网络检测入口)

## 让你的 Agent 开始工作

可以用已有的 TraeCode、WorkBuddy 或 Codex。告诉它订阅名称、预期出口地区和需要直连的业务。已有文件时给本地位置，订阅地址和节点密码留在设备上。

### 第一次配置或新增设备

```text
请按 https://github.com/YumoeZhung/claude-macos-network-config 的 AGENTS.md 和 docs/manual-setup.md，在这台设备上完成 Claude 网络配置。用我自己的订阅。只有原生订阅时请生成适合本设备的配置，已有本设备专用配置时就沿用。
先检查 Claude 是否在用。可以改网时，备份现状，保留我需要的直连业务，校验后导入并完成本机无账号检查。把需要我点的设置或授权告诉我。准备好后给我当前卡片、最终节点和验收网页，等我反馈再给结论。
```

### 更新已有订阅

```text
请按 https://github.com/YumoeZhung/claude-macos-network-config 的 AGENTS.md 和 docs/subscription-update.md，更新我实际使用的定制卡。请在本机找到上次验收的配置和本轮原生订阅，用仓库更新器生成新文件，保留原有分流、直连例外和主备选点。若节点下线或格式大改，请查明原因再处理。
本轮范围是【例如：在 Windows 更新并启用，或只生成 Mac、Windows 和 Android 三端文件】。请先检查 Claude 是否在用。仅生成时告诉我各端文件位置。需要启用时请保留旧卡，校验、导入并完成终端与实际连接检查，再让我用浏览器验收。
```

Claude 正在运行时，Agent 可以先读文件。等受影响的任务结束后，再启用新卡、重启浏览器或开始主动检测。**只更新订阅时，沿用已确认的个人设置**，直接在更新后的那台设备复验。

## 本人要做的设置

首次配置或新增设备时，只看自己的平台。语言、时区与位置权限按日常使用和隐私偏好选择。常规 DNS 交给 Clash，实际出口和解析器在下一节验收。

### 电脑上的 Chrome

在平时使用的 Chrome 个人资料中操作。

1. **网站首选语言。** 在地址栏输入 `chrome://settings/languages`。在「首选语言 / Preferred languages」添加日常使用的语言，例如 English (United States)，点旁边的 ⋮ 移到顶部。Windows 如果还想改 Chrome 菜单，在该语言的 ⋮ 选择「以这种语言显示 Google Chrome」，等可以中断浏览器时重启。Mac 的 Chrome 菜单通常随 macOS 的应用语言。[Chrome 语言帮助](https://support.google.com/chrome/answer/173424)
2. **使用安全 DNS。** 输入 `chrome://settings/security`，在「安全 / Security」找到「使用安全 DNS / Use secure DNS」，**关闭**。这样浏览器的常规解析可以交给系统与 Clash。如果开关灰色且显示由组织管理，把状态告诉 Agent，由它核对策略。[Chrome 安全设置](https://support.google.com/chrome/answer/10468685)

### 电脑系统

| 平台 | 本人在哪里确认 |
|---|---|
| macOS | **System Settings → General → Language & Region** 看首选语言和地区。**General → Date & Time** 看时区。若要手选，关闭 **Set time zone automatically using your current location** 后选城市，日期与时间仍可自动校准。系统定位在 **Privacy & Security → Location Services**。 |
| Windows 11 | **设置 → 时间和语言 → 语言和区域** 看显示语言，**日期和时间** 看时区。位置权限在 **设置 → 隐私和安全性 → 位置**。家庭中文版若只允许中文显示，保留中文，按上节单独设置 Chrome 的语言即可。 |

12 月 10 日核对的 Mac 为英语优先、日本地区、东京时区，用户确认已关闭系统定位。这些是这台 Mac 的个人选择。其他设备以本人当下的设置为准。

### Android 手机

电脑 Agent 可以生成手机专用配置。你在 Clash Meta 导入它，在手机上确认 VPN 授权、私人 DNS、Chrome 安全 DNS、语言和时区，以及应用权限与后台设置。用这部手机常用的网络验收。具体点哪里见[手机导入顺序](docs/android.md#设置顺序)和[手机系统设置](docs/android.md#小米系统设置)。

## 网络检测入口

在电脑上，等 Agent 完成本机检查后再打开检测页。在手机上，先确认 Clash Meta 已连接并选好节点。用平时使用的网络，在没有 Claude 登录态的浏览器窗口验收。整轮保持同一卡片和节点。

| 打开哪个页面 | 你看什么 |
|---|---|
| [CleanIP](https://cleanip.io/claude) | 在「Claude 看到的出口 IP」看 `claude.ai`、`api.anthropic.com`、`platform.claude.com` 三行。地区应符合预期。使用 IPv4 优化版时，三行应在本轮显示同一 IPv4，浏览器应未检出公网 IPv6。更新后可以出现新的 IP。 |
| [Net.Coffee 的 Claude 检测](https://ip.net.coffee/claude/) · [WebRTC](https://ip.net.coffee/webrtc/) | 看 Claude 出口的地区，再看 WebRTC 是否出现本地运营商的公网地址。区分 Claude 出口、DNS 解析器和 WebRTC 候选，各栏可以显示不同 IP。 |
| [DNSLeakTest](https://www.dnsleaktest.com/) | 点 **Extended test**，等所有轮次完成。看解析器的运营商和地区。若同时出现预期的公共 DNS 和本地宽带运营商，把两者都反馈给 Agent。 |
| 可选 · [IPinfo.CV](https://ipinfo.cv/claude-ai-check) | 想复核浏览器出口时，看出口 IP、国家或地区及网络归属（ASN），与同轮 CleanIP 的浏览器出口对照。 |
| 可选 · [BrowserLeaks DNS](https://browserleaks.com/dns) | 想复核 DNSLeakTest Extended 的结果时，对照两站列出的解析器、运营商和地区，留意是否出现本地宽带运营商。 |

可以直接回复 Agent：`设备 __，卡片／节点 __，CleanIP 三站地区 __、是否同一 IPv4 __、浏览器 IPv6 __，WebRTC __，Extended 的运营商和地区 __。` 只有耗时、空白或超时就写「未测到」。看见意外出口或本地运营商地址时，先保持 Claude 关闭，让同一 Agent 对照连接记录排查，修复后在本设备复测。需要核对网站分流或补做 DNS 对照时，按[检测明细](docs/network-checks.md)操作。

## 必须按这个顺序做

**首次准备**依次完成电脑无账号验收、手机独立验收、手机官方 App 登录及订阅确认，最后登录电脑。**已有手机订阅，只加一台电脑**，先在新电脑完成第 0–4 步。只配网络到这里就结束，需要登录时核对同一账号的已有权益后接第 8–9 步。

<details>
<summary>展开 Agent 的分步操作与交接条件</summary>

| 阶段 | 操作 | 进入下一阶段的条件 |
|---|---|---|
| 0. 退出与清理 | 完成任务，关闭这台设备上正在使用的 Claude 网页、Desktop、Code、扩展和自动任务。若有旧浏览器会话，按已确认范围清理 Claude 站点数据 | 已确认活动会话结束，清理范围和影响已知 |
| 1. 电脑留回滚 | 按 [Windows 手册](docs/windows-runbook.md)或 [macOS 手册](docs/macos-runbook.md)记录当前订阅、节点和网络服务，私下备份 | 可恢复原网络设置，备份不进 Git |
| 2. 电脑建独立配置 | 先列出需保留的业务直连，再使用本设备的完整 YAML 或从自有原生订阅生成候选 | 原订阅和既有业务规则已保留，节点凭据留在本机 |
| 3. 电脑配 DNS / IPv6 | 常规 DNS 绑定选择组，节点域名独立解析。macOS 按手册关闭适用上网服务的 IPv6，Windows 保留系统 IPv6 组件，核对 TUN 严格路由 | 本机内核校验通过，加载后核对实际生效的 DNS、IPv6 和路由 |
| 4. 电脑无账号验收 | Agent 按设备手册核对终端探针、CDN 和实际代理链，然后由本人用[网络检测入口](#网络检测入口)检查出口、DNS 和 WebRTC | 完成[登录前检查点](#登录前检查点)，此时尚未安装或登录新的 Claude 客户端 |
| 5. 手机环境 | 转到 [Android 手册](docs/android.md#设置顺序)，配 Clash Meta、DNS / IPv6、VPN 双开关和代理保活，在实际使用的网络独立验收 | 已取得手机自己的验收结果，尚未下载安装新的 Claude App |
| 6. 手机安装与登录 | 从 Google Play 下载官方 Claude，设置权限与后台限制，再由用户登录 | 使用预定账号，网络仍为已验收配置 |
| 7. 手机确认订阅 | 已订阅者直接核对账号权益。需要开通时，核对 Play 商店国家、付款资料、金额和续费条款，由用户完成授权付款 | 用户确认同一 Claude 账号的 Pro 已生效 |
| 8. 最后登录电脑 | 复核电脑环境未变化，再安装官方桌面客户端（如尚未安装）并登录同一账号；按需配置 Code | 分清 Pro 登录与 API / Gateway，核对账号权益 |
| 9. 使用中复核 | 用户正常使用 Claude 时，Agent 在 Clash 连接表中被动核对这次请求 | Claude / Code 的实际请求走预期节点 |

阅读手册、在临时目录用 `mihomo -t` 校验候选文件时，Claude 可以继续运行。启用新配置、切换节点、重载内核、改系统网络或开始主动网络验收前，先结束相关 Claude 会话。已有的官方客户端和已确认的订阅权益可以继续使用。

Cookie 清理放在电脑网络配置之前，目的是**避免后续登录沿用旧账号，尤其是自动恢复已封停账号的会话**。默认只清理 `claude.ai` 及实际使用的 Claude 登录站点。仅在本人明确选择时，才在 Chrome 选择“删除所有 Cookie 和网站数据”（时间范围选所有时间）。这会使其他网站退出登录，包括 EAS / DSW 等工作页面。密码、历史等其他资料应保留。清理后仍要在登录页核对预定账号。具体操作与清理范围见 [Windows 手册第 1 步](docs/windows-runbook.md#1-记录原值保留可切回的网络)和 [macOS 手册第 0 节](docs/macos-runbook.md#0-只读确认客户端已退出)。

**电脑哪些应用或站点直连，由使用者自行选择。** Agent 先整理用户的直连清单，再配置对应规则和必要的 DNS 例外，并验证业务。Typeless、向日葵、EAS、DSW 只是本次案例，不默认加入其他人的配置；也不把整个 Chrome 设为直连。

</details>

## 登录前检查点

<details>
<summary>展开 Agent 的技术验收清单</summary>

- [ ] 原订阅、原网络设置、回滚步骤均已记录。
- [ ] 电脑由 TUN 接管、手机由 VPN 接管，规则模式生效。需要固定出口时，核对手动组的末级节点。
- [ ] Claude 及 Anthropic 域名没有命中 DIRECT、直连 DNS 策略或应用绕过列表。
- [ ] DNS 上游连接走选定代理，节点域名解析不会依赖尚未建立的代理造成循环。
- [ ] 常规 DNS 测试未出现未经解释的本地运营商解析器。
- [ ] 已用上节的工具交叉检查。网站分流中的国内 IPv4 出口已逐项解释，Claude 及验证依赖没有意外直连。
- [ ] Clash 的 `ipv6: false`、`dns.ipv6: false` 已核对；macOS 核对现有上网服务 IPv6，Windows 核对实际适配器、IPv6 地址、路由与字面地址探针。
- [ ] 指定公网 IPv6 地址的测试失败，同时 IPv4 测试成功。
- [ ] 三个 Claude 主站在本轮新连接中看到的出口地区符合预期。订阅更新后可以使用新 IP。能取得 CDN 入口时另行核对，地区异常已解释或排除。
- [ ] 用户要求直连的应用仍按原目标工作。

Agent 将终端和连接表实测、本人的浏览器反馈分别记入每台设备的[验收报告](templates/acceptance-report.md)。缺少的项目写「未验证」，异常修复后重新收集该设备的结果。

</details>

## 手机使用前再检查

先确认手机 VPN 已连接，所选配置和节点正确。要在用完 Claude 后恢复普通直连，先结束任务并强行停止 App，再处理 VPN，下次先恢复 VPN 并验收。[手机退出和恢复顺序](docs/android.md#退出-claude-后恢复境内直连的顺序)

## 订阅维护与排错

| Agent 遇到的情况 | 操作入口 |
|---|---|
| 首次配置，想在一张卡里保留主用和备用节点 | [按设备选择 IPv4 优化版或 DNS 跟随版](docs/manual-setup.md#每台设备选哪一种配置) |
| 原生订阅已更新，要同步所用的定制卡 | [单端维护一张或两张](docs/subscription-update.md#每次运行) · [三端各一张或各两张](docs/subscription-update.md#一次生成三端配置) |
| 原生代理组、协议或规则大改，普通更新停止 | [查看真实结构差异，选择沿用本地分流或迁移新分组](docs/subscription-update.md#原生代理组或规则大改时) |
| 更新器报错或需要支持新订阅格式 | [本机诊断、修复和复验](docs/subscription-update.md#更新器停止时) |
| 在 Game 日本备用和 Large 日本04 主用之间切换 | [三种设备的开关与验收](docs/subscription-update.md#切换主用和备用) · [给 Windows Agent 的复测指令](docs/windows-runbook.md#交给-windows-agent-复测) |
| Windows 网页出口正常，DNS 检测却出现本地运营商 | [核对严格路由、活动网卡与实际 DNS 路径](docs/windows-runbook.md#3-dns-出现本地运营商时) |

## 我们如何理解 Claude 的账号风控

**我们的工作假设：防止国内模型厂商通过账号集群大规模蒸馏，是理解 Anthropic 账号风控的重要背景。** Anthropic 已公开披露并处置此类攻击。因此，我们优先关注正常个人使用与规模化滥用之间的区别：账号由本人使用、客户端来源清楚、付款有授权、网络出口稳定、DNS 和实际请求路径协调。

“越像一个真人、越像一个长期在境外正常使用的真人”是发起人的直觉判断；本仓库把其中可执行的部分落实为**真实、稳定、可解释的个人使用环境**，不把它写成已测出的封号概率公式，也不据此伪造身份、地址、定位或设备指纹。反蒸馏之外，官方还执行其他安全、付款及地区政策，账号地区资格应先按官方要求确认。

我们采用保守的工程标准：发现 DNS 旁路、公网 IPv6 直连或请求出口异常，就暂停登录并修复；不等账号出问题后再排查。

## 本次实测经历

截至 **2026-11-12**：

- 使用独立的 Clash Verge 本地配置，实现 DNS 跟随手动选择的节点；原订阅保留，便于回滚。
- Claude 的三个主要域名经同一个日本节点访问，目标端诊断均返回日本出口和 `NRT` CDN 入口。
- Clash 的 `ipv6`、`dns.ipv6` 已关闭；macOS 现有 Wi-Fi、Thunderbolt Bridge 服务的 IPv6 均为 Off。
- Claude Desktop 及内置 Code 响应期间，采样连接经过 TUN 和选定节点。
- 通过 Android Google Play 订阅 Pro，使用经持卡人授权的 Mastercard，订阅时没有弹出 KYC；随后桌面端正常使用。

这是一次已走通的配置和短期使用记录，观察截止日期如上；后续使用记录应另行更新，不能写成长达半年的本仓库实测。详见 [现场记录](docs/field-notes.md)。

**2026 年 11 月 17 日**，Mac 本地配置撤销 105 条非必要直连例外，整份订阅从 2,479 条规则降至 2,374 条，当天尚未同步到手机。[直连规则收紧](docs/rule-tightening.md)

**2026 年 11 月 25 至 26 日的出口复测。** 本机关闭 IPv6 后，部分日本节点仍用 IPv6 访问 Claude 站点。Mac 改用独立的真实 IPv4 配置后，三个主站与浏览器回显同一 IPv4。Android 首次导入后主站探测失败，用户关闭 Clash Meta 的附加 HTTP 系统代理，再用手机 Chrome 确认三站出口一致、浏览器未探测到 IPv6、DNSLeakTest Extended 显示东京 Cloudflare。[选点过程、配置对照与手机实测](docs/ipv4-egress-case.md)

**2026 年 12 月 2 日的 Windows 复测。** 用户在同一台电脑上分别验收了 DNS 跟随版和 IPv4 出口版。开启严格路由后，每份配置下的三个主站都显示同一个 IPv4。两轮 DNSLeakTest Extended 都未再列出中国移动解析器。[Windows 真机验收](docs/ipv4-egress-case.md#windows-真机验收)

**2026 年 12 月 10 日**，用户确认 Mac 和 Android 已应用更新后的四节点 IPv4 卡，Android 人工验收通过。当天整理时，Windows 同批新卡待真机验收。上面的 12 月 2 日数据属于上一版。

## 文件导航

- [首次配置手册](docs/manual-setup.md)和[订阅更新手册](docs/subscription-update.md)供本机 Agent 执行。[AGENTS.md](AGENTS.md)列出操作范围与停止条件。
- 按设备查设置和终端命令，可用 [Windows 手册](docs/windows-runbook.md)、[macOS 手册](docs/macos-runbook.md)及 [Android 手册](docs/android.md)。
- [多站点检测与结果判读](docs/network-checks.md)：CleanIP、Net.Coffee、DNSLeakTest 等站点的字段与检查顺序。
- [日本节点的 IPv4 出口与 Android 实测](docs/ipv4-egress-case.md)记录了节点筛选、SSR 转发对照、手机附加 HTTP 代理和 STUN 排查。
- [DNS / IPv6 技术说明](docs/dns-and-ipv6.md)：为什么这样配、如何判断地区不一致。
- [现场记录](docs/field-notes.md)：成功经历、踩坑、已经做过和没有做过的检查。
- [维护与经验补充](docs/maintenance-and-findings.md)：原生与跟随版对比、订阅更新、检测工具误报及当前待办。
- [直连规则收紧与回滚](docs/rule-tightening.md)：105 条例外删除、GeoIP / MATCH 解释、运行态验收与节点故障范围。
- [资料与帖子对照](docs/sources.md)：网络工程建议的取舍和官方来源。
- [配置片段](templates/profile-overlay.example.yaml)：仅供合并，不能直接导入作为完整订阅。
- [验收报告模板](templates/acceptance-report.md)：给用户交付，也便于下一个 Agent 接手。

Agent 在 macOS 上可用[只读盘点脚本](scripts/inspect_macos.py)取得初步状态。Windows 实机对照、macOS 采样和 Android 用户反馈的日期与来源见各自记录。
