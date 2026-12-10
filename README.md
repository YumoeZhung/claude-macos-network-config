# Claude 登录前的网络配置与验收

电脑使用 Windows 或 macOS、Clash Verge Rev 和 Mihomo，手机使用 Android Clash Meta。首次使用时，先在电脑做无账号网络验收，再独立验收手机，在手机登录官方 App 并确认订阅，最后回到电脑登录。开始前请核对 [Claude 支持的地区](https://www.anthropic.com/supported-countries)。

| 谁来操作 | 从这里开始 |
|---|---|
| 我自己配置 | 打开[人工准备指南](docs/manual-setup.md)。已有本机完整 YAML，按设备手册备份、校验、导入并验收。手里只有原生订阅，先[生成本设备的候选文件](docs/manual-setup.md#只有原生订阅时首次在本地生成)。 |
| 我请本机 Agent 配置 | 把[起始指令](#让你的-agent-开始工作)发给 Agent，说明目标设备和本次授权范围。Agent 先读 [AGENTS.md](AGENTS.md)，从只读检查开始。 |

设备已经配好，要更新订阅、切换主备或排查 DNS 时，直接看[订阅维护与排错](#订阅维护与排错)。

## 必须按这个顺序做

首次准备从第 0 步开始，某一步验收失败时，先修复或回滚，再复测。**已有同一账号的有效手机订阅，只新增一台电脑**时，在新电脑完成第 0–4 步。若本次只配网络，到第 4 步即可交付验收结果。要登录这台电脑时，核对已有手机权益，再接第 8–9 步。

| 阶段 | 操作 | 进入下一阶段的条件 |
|---|---|---|
| 0. 退出与清理 | 完成任务，关闭这台设备上正在使用的 Claude 网页、Desktop、Code、扩展和自动任务。若有旧浏览器会话，按已确认范围清理 Claude 站点数据 | 已确认活动会话结束，清理范围和影响已知 |
| 1. 电脑留回滚 | 按 [Windows 手册](docs/windows-runbook.md)或 [macOS 手册](docs/macos-runbook.md)记录当前订阅、节点和网络服务，私下备份 | 可恢复原网络设置，备份不进 Git |
| 2. 电脑建独立配置 | 先列出需保留的业务直连，再使用本设备的完整 YAML 或从自有原生订阅生成候选 | 原订阅和既有业务规则已保留，节点凭据留在本机 |
| 3. 电脑配 DNS / IPv6 | 常规 DNS 绑定选择组，节点域名独立解析。macOS 按手册关闭适用上网服务的 IPv6，Windows 保留系统 IPv6 组件，核对 TUN 严格路由 | 本机内核校验通过，加载后核对实际生效的 DNS、IPv6 和路由 |
| 4. 电脑无账号验收 | 用[网络检测入口](#网络检测入口)交叉检查出口、DNS 和 WebRTC，再按设备手册核对终端探针、CDN 和实际代理链 | 完成[登录前检查点](#登录前检查点)，此时尚未安装或登录新的 Claude 客户端 |
| 5. 手机环境 | 转到 [Android 手册](docs/android.md#设置顺序)，配 Clash Meta、DNS / IPv6、VPN 双开关和代理保活，在实际使用的网络独立验收 | 已取得手机自己的验收结果，尚未下载安装新的 Claude App |
| 6. 手机安装与登录 | 从 Google Play 下载官方 Claude，设置权限与后台限制，再由用户登录 | 使用预定账号，网络仍为已验收配置 |
| 7. 手机确认订阅 | 已订阅者直接核对账号权益。需要开通时，核对 Play 商店国家、付款资料、金额和续费条款，由用户完成授权付款 | 用户确认同一 Claude 账号的 Pro 已生效 |
| 8. 最后登录电脑 | 复核电脑环境未变化，再安装官方桌面客户端（如尚未安装）并登录同一账号；按需配置 Code | 分清 Pro 登录与 API / Gateway，核对账号权益 |
| 9. 使用中复核 | 用户正常使用 Claude 时，由本人或 Agent 在 Clash 连接表中核对这次请求 | Claude / Code 的实际请求走预期节点 |

阅读手册、在临时目录用 `mihomo -t` 校验候选文件时，Claude 可以继续运行。启用新配置、切换节点、重载内核、改系统网络或开始主动网络验收前，先结束相关 Claude 会话。已有的官方客户端和已确认的订阅权益可以继续使用。

Cookie 清理放在电脑网络配置之前，目的是**避免后续登录沿用旧账号，尤其是自动恢复已封停账号的会话**。默认只清理 `claude.ai` 及实际使用的 Claude 登录站点。仅在本人明确选择时，才在 Chrome 选择“删除所有 Cookie 和网站数据”（时间范围选所有时间）。这会使其他网站退出登录，包括 EAS / DSW 等工作页面。密码、历史等其他资料应保留。清理后仍要在登录页核对预定账号。具体操作与清理范围见 [Windows 手册第 1 步](docs/windows-runbook.md#1-记录原值保留可切回的网络)和 [macOS 手册第 0 节](docs/macos-runbook.md#0-只读确认客户端已退出)。

**电脑哪些应用或站点直连，由使用者自行选择。** Agent 先整理用户的直连清单，再配置对应规则和必要的 DNS 例外，并验证业务。Typeless、向日葵、EAS、DSW 只是本次案例，不默认加入其他人的配置；也不把整个 Chrome 设为直连。

## 让你的 Agent 开始工作

把下面这段话发给能操作本机的 Agent，方括号中只保留符合你情况的选项。

```text
本次目标是 [首次准备 / 手机订阅已核实，给第二台电脑配网络 / 电脑已验收，继续配置手机]。当前设备是 [Windows / macOS / Android]。
仓库地址是 https://github.com/YumoeZhung/claude-macos-network-config
请先读 AGENTS.md，再对照 README.md 的“必须按这个顺序做”，从本次目标对应的阶段开始。Windows 用 docs/windows-runbook.md，macOS 用 docs/macos-runbook.md，手机用 docs/android.md。
先只读检查本设备的 Claude 会话。电脑分别查 Desktop、Code、网页、扩展和后台任务，手机查官方 App。如果仍在使用，先让我结束任务，再进行需要改网或主动验收的步骤。
配置电脑前，确认浏览器里是否有旧 Claude 会话，按已确认的范围清理站点数据。备份现有设置，记下回滚方法，确认我希望保持直连的应用和站点。
在已授权范围内配置。如果只有原生订阅，先按 docs/manual-setup.md 在本地生成候选。拿到本设备的完整 YAML 后，校验并作为独立本地配置导入，核对客户端覆写和实际生效的设置。保留原订阅，按我的直连清单配置并验收，不把整个浏览器设为直连。
不要收集或上传我的订阅链接、节点密码、账号凭据、聊天内容、Cookie、付款资料。
首次准备时，先用测试网站及终端命令完成电脑无账号验收，再独立配置和验收手机。手机通过后才下载官方 Claude App，由我登录并核对订阅。确认权益后，最后在已验收的电脑登录同一账号。
如果本次只给第二台电脑配网络，完成该电脑无账号验收后就交付。需要登录时核对同一账号已有的手机订阅。若电脑已验收、本次接着配手机，从 Android 手册的“设置顺序”开始。
不要代发测试聊天、代填身份材料或代付费。
最后按 templates/acceptance-report.md 交付本设备的结果、未验证项和回滚方法。
```

## 网络检测入口

按“综合初筛 → 网站分流 → DNS → WebRTC → 目标服务路径”的顺序检查。以下测试放在**登录前的无账号验收阶段**；已经在使用 Claude 时，先完成任务并退出，再主动检测。

| 入口 | 本仓库用它检查什么 |
|---|---|
| [IPinfo.CV 的 Claude AI IP 检测](https://ipinfo.cv/claude-ai-check) | 初筛时记录出口国家、ASN、网络属性和环境提示。DNS 与 WebRTC 按下方专项入口复核 |
| [CleanIP 的 Claude 检测](https://cleanip.io/claude) | 在“Claude 看到的出口 IP”逐行比对 `claude.ai`、`api.anthropic.com`、`platform.claude.com` 和浏览器 IPv4，再看浏览器 IPv6、商业 VPN 标签及未计分项 |
| [Net.Coffee：IP 查询与网站分流](https://ip.net.coffee/) | 比较访问不同目标的实际出口，排查浏览器是否还会向某些目标暴露国内 IPv4 |
| [Net.Coffee 的 Claude 检测](https://ip.net.coffee/claude/) | 核对国内 IPv4、Cloudflare、Claude 三张出口卡的实际 IP 和地区，按该次出口查信任分与滥用记录 |
| [DNSLeakTest Extended](https://www.dnsleaktest.com/) | 选择 Extended test，记录所有递归解析器的运营商和城市，再与目标域名的 DNS 上游路径核对 |
| [BrowserLeaks DNS](https://browserleaks.com/dns) / [Net.Coffee DNS](https://ip.net.coffee/dns/) / [IPinfo.CV DNS](https://ipinfo.cv/dns-leak-check) | 独立查询解析器地址及运营商，与 DNSLeakTest 结果交叉验证 |
| [Net.Coffee WebRTC](https://ip.net.coffee/webrtc/) / [IPinfo.CV WebRTC](https://ipinfo.cv/webrtc-check) | 核对浏览器候选公网地址与预期代理出口，单独排查 UDP 路径 |

**DNS 解析器、网站看到的 IPv4 出口、WebRTC 候选地址是不同检查项。** 综合评分不能替代这些明细。阿里云 EAS / DSW 等用户明确要求的直连应保留；发现国内出口时查具体域名与命中规则，不为了页面全绿把整个浏览器改为代理。

详细操作、Cloudflare 中国案例及停止条件见 [多站点检测与结果判读](docs/network-checks.md)。

## 登录前检查点

- [ ] 原订阅、原网络设置、回滚步骤均已记录。
- [ ] TUN 开启，规则模式生效，手动选定节点；需要固定出口时不使用自动轮换组。
- [ ] Claude 及 Anthropic 域名没有命中 DIRECT、直连 DNS 策略或应用绕过列表。
- [ ] DNS 上游连接走选定代理，节点域名解析不会依赖尚未建立的代理造成循环。
- [ ] 常规 DNS 测试未出现未经解释的本地运营商解析器。
- [ ] 已用上节的工具交叉检查。网站分流中的国内 IPv4 出口已逐项解释，Claude 及验证依赖没有意外直连。
- [ ] Clash 的 `ipv6: false`、`dns.ipv6: false` 已核对；macOS 核对现有上网服务 IPv6，Windows 核对实际适配器、IPv6 地址、路由与字面地址探针。
- [ ] 指定公网 IPv6 地址的测试失败，同时 IPv4 测试成功。
- [ ] 三个 Claude 主站在本轮新连接中看到的出口地区符合预期。订阅更新后可以使用新 IP。能取得 CDN 入口时另行核对，地区异常已解释或排除。
- [ ] 用户要求直连的应用仍按原目标工作。

本人或 Agent 都可以把每台设备的结果记入[验收报告](templates/acceptance-report.md)，注明采样条件与来源。无法取得某项证据时填写“未验证”，不要用别人的截图、电脑端结果或相同节点名称代替本机验收。

## 手机使用前再检查

除了 Clash Meta 的 DNS / IPv6 配置，还建议在手机 VPN 设置中同时开启 **“始终开启的 VPN”** 与 **“屏蔽未使用 VPN 的所有连接”**；把 **Claude、Google Play 商店** 的省电策略设为 **“禁止后台运行”**，而 **Clash Meta 保持后台无限制并允许自启动**。系统文案可能不同，须按实际界面核对。禁止后台运行不等于强行停止；切节点前仍须停止 Claude。具体步骤和验收见 [Android / 小米补充](docs/android.md)。

要退出 Claude 后恢复境内直连，先在系统应用信息中**强行停止 Claude**，再按需解除 VPN 阻断并断开 VPN；下次先恢复代理与保护开关、验收后再开 Claude。阻断仍开启时，关闭 VPN 通常会断网，不会自动恢复直连。

## 订阅维护与排错

| 我现在遇到的情况 | 操作入口 |
|---|---|
| 原生订阅已更新，要重新生成两种派生配置 | [单设备离线更新](docs/subscription-update.md) · [一次生成 Mac、Windows、Android 共六份](docs/subscription-update.md#一次生成三端配置) |
| 原生代理组、协议或规则大改，普通更新停止 | [查看真实结构差异，选择沿用本地分流或迁移新分组](docs/subscription-update.md#原生代理组或规则大改时) |
| 更新脚本报错或需要支持新订阅格式，手边只有网页版 ChatGPT | [让网页版升级旧脚本的附件与提示词](docs/chatgpt-update-repair.md#请网页版把旧脚本升级为新脚本) · [其他报错的排查与本机验证](docs/chatgpt-update-repair.md) |
| 在 Game 日本备用和 Large 日本04 主用之间切换 | [三种设备的开关与验收](docs/subscription-update.md#切换主用和备用) · [给 Windows Codex 的复测指令](docs/windows-runbook.md#交给-windows-codex-复测) |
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

**2026-11-17 更新**：Mac 本地配置撤销 105 条非必要直连例外，规则从 2,479 条降至 2,374 条，DNS 与节点选择未变。保留本地网络、明确业务、国内 IP / 国内媒体规则，其余默认代理。这是整份订阅的规则数，不是 Claude 专用规则数；手机尚未同步。完整变更、实测边界和回滚流程见 [直连规则收紧](docs/rule-tightening.md)。

**2026 年 11 月 25 至 26 日的出口复测。** 本机关闭 IPv6 后，部分日本节点仍用 IPv6 访问 Claude 站点。Mac 改用独立的真实 IPv4 配置后，三个主站与浏览器回显同一 IPv4。Android 首次导入后主站探测失败，用户关闭 Clash Meta 的附加 HTTP 系统代理，再用手机 Chrome 确认三站出口一致、浏览器未探测到 IPv6、DNSLeakTest Extended 显示东京 Cloudflare。[选点过程、配置对照与手机实测](docs/ipv4-egress-case.md)

**2026 年 12 月 2 日的 Windows 复测。** 用户在同一台电脑上分别验收了 DNS 跟随版和 IPv4 出口版。开启严格路由后，每份配置下的三个主站都显示同一个 IPv4。两轮 DNSLeakTest Extended 都未再列出中国移动解析器。[Windows 真机验收](docs/ipv4-egress-case.md#windows-真机验收)

## 文件导航

- [人工准备指南](docs/manual-setup.md)按已有完整 YAML 和只有原生订阅两种情况指路。[AGENTS.md](AGENTS.md)列出 Agent 的操作范围与停止条件。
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

在 macOS 上做只读盘点时，可在仓库根目录运行下面的命令。

```bash
python3 scripts/inspect_macos.py
```

它不会联网测试、修改配置、退出应用或启动 Claude；输出仅是初步盘点，不能替代运行态与目标端验收。本仓库不附机场订阅、真实节点服务器、账户或支付材料，也不推荐购买“防封”设备、代 KYC、指纹伪装服务。

README 最近整理于 **2026-12-09**。Windows 实机对照、macOS 采样和 Android 用户反馈的日期与来源见各自记录。
