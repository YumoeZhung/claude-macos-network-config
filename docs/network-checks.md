# 多站点检测：出口、分流、DNS 与 WebRTC

用户从 [README 的浏览器验收表](../README.md#网络检测入口)开始，在每台设备日常使用的网络上读取页面结果。Agent 在同一卡片和节点下对照系统状态、终端及实际连接，负责排查异常、记录证据和安排复测。[Windows 手册](windows-runbook.md) · [macOS 手册](macos-runbook.md) · [Android 手册](android.md)

全局顺序为电脑先验收、手机后验收，之后才在手机下载官方 App 并登录 / 订阅，最后登录电脑。新装用户无需安装 Claude 就能执行这些网络测试；初始浏览器旧会话清理按 macOS 手册第 0 节完成。

## 0. 前提与记录

先完成 Claude 任务，退出 Desktop、Code、扩展及相关自动任务；保持待验收的订阅、节点和 TUN 设置。检测页会主动访问多个目标、查询 DNS 或发送 STUN 请求，**不是被动检查**。用户仍在使用 Claude 时，不自行打开检测页或点击重测。

记录时间、设备、浏览器、网络类型、当前配置和最终节点。所有站点尽量在同一环境、相近时间运行；不要为取得好看的结果换节点、切全局模式、关闭 TUN 或安装修复插件。第三方页面建议不是配置变更授权。

将原始 IP、截图、解析器清单及规则链留在私有报告；公开仓库只留脱敏结论。工具打不开、请求失败或结果为空时填写“未验证”，不要填“通过”。

## 1. 浏览器出口初筛

如需复核 CleanIP 的浏览器出口，可选用 IPinfo.CV 的 Claude 检测页，记录出口 IP、国家或地区、ASN 及网络属性。比较地区标签前，先确认两站显示的是同一个 IP。也可在 IPinfo.io 查询 IP、ASN 和地理标签。[IPinfo.CV Claude 检测](https://ipinfo.cv/claude-ai-check) · [IPinfo.io](https://ipinfo.io/)

IPinfo.CV 已核对页面说明和独立 DNS / WebRTC 入口；**本次文档更新没有执行其完整浏览器检测，不记录为本机已通过**。页面写“DNS 需复核”时，应进入解析器测试，不能仅凭提示认定发生泄漏。

## 2. Net.Coffee：查各目标实际看到的 IPv4 出口

打开 [ip.net.coffee](https://ip.net.coffee/)，查看首页出口以及“网站分流测试”，等待各项完成。按行记录目标名称、出口 IP、地区，并结合 Clash 连接界面或本地 `/connections` 核对**具体域名、命中规则、DIRECT / 代理链**。不要仅根据目标名称猜域名。

判读顺序：

1. 首页显示预期日本出口，仅说明这次首页请求走了日本，不能覆盖页面中其他目标。
2. 某行出现国内 IPv4，说明该目标看到了国内出口；这是 HTTP / HTTPS 分流检查，与 DNS 解析器国籍不同。
3. 若为用户明确要求的 EAS、DSW 等业务直连，记录为预期例外，并验证业务仍可用。
4. 若为 Claude、身份验证依赖或原本应代理的目标，暂停登录，先排查规则优先级与实际链路。
5. 陌生目标、未知或超时先记待核查；不自动添加直连或代理规则，也不删除所有国内直连规则。

### 现场案例：Cloudflare 中国

2026-11-12，用户在 Net.Coffee 看到多数测试项为日本出口，“Cloudflare 中国”为国内联通出口。随后被动连接记录确认该项请求 `www.cloudflare-cn.com`，命中 `GeoIP CN → DIRECT`。这表明当时配置保留了原订阅的国内直连规则，**不只有 Typeless、向日葵等精确业务例外**。

这也说明：检测页面可汇总多个端点看到的不同出口。保留分流时，不应承诺“整个浏览器只暴露同一个 IP”；验收目标是解释各条路径，并确保应代理的 Claude 相关请求没有落入直连。

`www.cloudflare-cn.com` 与登录验证使用的 `challenges.cloudflare.com` 是不同域名。后者及其子域名、Claude 自身域名和验证过程中可能使用的 `dnstest.dev` 子域名，应分别核对规则及 DNS 路径。官方验证依赖会变化，参考 [Cloudflare 文档](https://developers.cloudflare.com/cloudflare-challenges/troubleshooting/challenge-solve-issues/)，不要把一个静态列表当成永久完整清单。

当时只读检查确认 `challenges.cloudflare.com` 已有优先于国内 GeoIP 的代理规则，并与 Claude 指向同一个日本节点；`dnstest.dev` 没有专门规则，仍需检查其实际匹配路径。**这些是历史配置观察，不是完整登录挑战验收，也没有在本次文档更新中补规则。**

单独代理 `www.cloudflare-cn.com` 只能改变该测试项的出口，不能代替验证依赖检查。不要为了测试全绿扩大到所有浏览器请求，也不要移除用户需要的业务直连。

### Claude 检测页的三个出口栏与 CDN

不要混淆首页“网站分流测试”和 [Net.Coffee Claude 检测页](https://ip.net.coffee/claude/) 的字段。2026-11-13 阅读该页脚本时确认：

| 页面字段 | 当时的探针 | 能说明什么 |
|---|---|---|
| 中国 IPv4 出口 | 先请求 `https://2026.ip138.com/`，失败后请求 `https://my.ip.cn/` | 这些探针看到的来源 IP；栏目名称不保证结果一定是国内 |
| Cloudflare 出口 IP | `https://1.1.1.1/cdn-cgi/trace` | Cloudflare 探针看到的来源 IP，不是 CDN 机房地址 |
| Claude 出口 IP | `https://claude.ai/cdn-cgi/trace` | Claude 目标诊断返回的来源 IP / 地区 |

当时 Claude 探针只提取 `ip`、`loc`，没有在该卡片展示 `colo`。因此这张综合报告不能代替 [目标端 CDN 验收](macos-runbook.md)：另记录 `colo` / `CF-Ray` 才能判断入口机房。之前的 JP / NRT 结论来自单独的目标端检查，不是从“Cloudflare 出口 IP”推断。

**2026-11-18 补充：** Net.Coffee 另有 [Cloudflare 边缘节点检测页](https://ip.net.coffee/cloudflare/)。核对其 [页面代码](https://ip.net.coffee/cloudflare/cloudflare-page.js?v20260916d)，顶部出口和机房卡片读取的是 `https://ip.net.coffee/cdn-cgi/trace` 的 `ip` / `colo`；下方比较模块另查多个站点。因此顶部显示 NRT，只证明访问 Net.Coffee 的该次请求命中东京机房，不能直接替代访问三个 Claude 域名时的结果。

这两种检测读取 CDN 字段的原理相近，但原会话还核查了三个 Claude 域名各自的真实 DNS、经代理的 DoH 对照和 Clash 实际代理链。可复制的分步命令见 [macOS 手册第 5.4 节](macos-runbook.md#54-目标域名与-cdn必做)。网页内容与探针可能更新，应记录测试日期；本次查阅代码不是本机网络验收。

Claude 综合检测页的 DNS 通过随机子域名与结果接口取得解析器，再显示其中一个结果；需要完整清单时用独立 DNS 页面。不得将单个卡片当成所有解析器都已展示。原生 / 跟随版的两张截图及配置对比见 [经验补充](maintenance-and-findings.md)。该网页的脚本会访问 Claude 域名，其跨站 Cookie 行为也在该文单列，避免把“无账号检测”误解成“不访问 Claude”。

### CleanIP 的三个主站与浏览器出口

完成第 0 节的会话退出检查后，用独立的空白浏览器资料或没有既有登录状态的无痕会话打开检测页。在“Claude 看到的出口 IP”逐行读取 `claude.ai`、`api.anthropic.com`、`platform.claude.com` 回显的地址，与“本地网络环境”的浏览器 IPv4、IPv6 分开记录。Net.Coffee 的三张卡包含国内和 Cloudflare 探针，只有其中一张访问 `claude.ai`。[CleanIP](https://cleanip.io/claude) · [Net.Coffee](https://ip.net.coffee/claude/)

只有耗时、“可连接”或页面代填的地址时，把该目标记为“未取得出口”。换节点后新建测试连接，核对末级节点和目标回显，避免把旧连接的结果算给新节点。查信誉时记录站点、实际出口、商业 VPN 标签、滥用记录和评分栏目。CleanIP 的 Claude 环境分还受浏览器项目影响。[四个候选的对照记录](ipv4-egress-case.md#按实际出口选节点)

## 3. DNS：必须看到解析器明细

常规验收在 DNSLeakTest 选择 **Extended test**，等全部轮次完成。如需第二个站点复核，可选用 BrowserLeaks DNS，在同一卡片和节点下比较两站列出的解析器、运营商和地区。若只在其中一站看到本地宽带运营商，把站点与对应结果一起反馈给 Agent。[DNSLeakTest](https://www.dnsleaktest.com/) · [BrowserLeaks DNS](https://browserleaks.com/dns)

其他可选的 DNS 检测入口包括 [Net.Coffee DNS](https://ip.net.coffee/dns/) 和 [IPinfo.CV DNS](https://ipinfo.cv/dns-leak-check)。

记录解析器 IP、运营商、地区与当前网页出口。测试域名的递归解析器和目标网页看到的来源 IP 不属于同一字段：网页出口是日本，DNS 仍可能出现本地联通解析器；反过来，DNS 已按预期代理，某个网站仍可能被规则直连。

- 出现未经解释的本地运营商解析器：暂停登录，查系统 / 浏览器 DNS、Clash 上游、fallback 与 nameserver-policy。
- 出现日本与美国公共解析器：核对具体服务商与路径，继续目标域名 / CDN 验收，不按国旗数判定。
- 同一个 IP 被不同数据库标为不同国家：先比较原始 IP 和查询时间，区分数据库分歧与实际换出口。
- 只有综合评分、基础风险提示或没有解析器明细：DNS 检查尚未完成。

最终仍需按 [DNS 技术说明](dns-and-ipv6.md) 和操作手册核查 DNS 上游实际代理链、Claude 目标解析及服务端 CDN 入口。

DNSLeakTest Extended 使用随机的 `*.test.dnsleaktest.com`。让检测域名按日常策略解析，同时核对三个实际目标的 A 查询、上游和末级节点。Cloudflare Turnstile 使用的 `dnstest.dev` 是另一个域名。[有无该分流规则的六轮对照](ipv4-egress-case.md#dnsleaktest-与目标域名)

## 4. WebRTC：核对有效地址和 UDP 路径

Claude 诊断里的 IP 是 HTTPS 请求的源地址。随机测试域名的权威服务器看到的是向它查询的递归解析器地址；即使发往公共 DoH 的连接确实经同一个节点，检测页仍可显示解析服务商自己的 IP。WebRTC 的 server-reflexive 候选是 STUN 服务看到的 NAT 映射，relay 候选属于 TURN 中继。三者没有逐字相等的技术要求。若预期 UDP 也走单一出口，却看到了本地运营商公网候选，需要单独查 UDP 路径。账号使用时间和检测站评分不能建立“三个 IP 相等即可防封”的因果关系。[DNSLeakTest 解释](https://www.dnsleaktest.com/what-is-a-dns-leak.html) · [ICE 候选定义](https://www.rfc-editor.org/rfc/rfc8445.html#section-5.1.1)

使用 [Net.Coffee WebRTC](https://ip.net.coffee/webrtc/) 或 [IPinfo.CV WebRTC](https://ipinfo.cv/webrtc-check)，必要时与 [BrowserLeaks WebRTC](https://browserleaks.com/webrtc) 交叉验证。记录候选地址、类型、是否为有效公网 IPv4 / IPv6，以及实际 HTTP 出口和可观察到的 STUN 连接链。

- 出现本地运营商公网 IP，即使同时有代理 IP，也要追踪这条旁路；不是只有“全部国内 IP”才处理。
- 候选公网地址与预期代理出口一致时，记录该浏览器本次采样结果。
- 无候选、超时或 UDP 被阻断时，注明原因与测试限制，不能填成“UDP 已正确代理”。
- 内网地址、mDNS 名称和格式非法的字符串，不计作已发现额外公网出口；不能仅看页面的“泄漏 IP 数”。

本页不会要求安装检测客户端或一键修复工具，也不自动申请麦克风权限。浏览器结果不能替代 Claude Desktop、Code 或手机 App 的连接检查。

## 5. 完成目标验收，再登录

电脑按对应的 [Windows 手册](windows-runbook.md) 或 [macOS 手册](macos-runbook.md) 完成目标域名、CDN、IPv6 和业务直连验收，再填写[验收报告](../templates/acceptance-report.md)。随后推进手机配置与独立验收、手机安装登录及订阅，最后回电脑登录。明确区分实测、用户反馈、历史结果与待验证。

任何未解释的本地 DNS、公网 IPv6 旁路、WebRTC 运营商出口，或 Claude / 验证请求直连，都先停在验收阶段处理。阿里云等已确认的业务直连单独记录；不把“所有站点分数全绿”作为验收目标。
