# 日本节点的 IPv4 出口与 Android 实测

2026 年 11 月 25 至 26 日，Mac 的系统网络服务和 Clash 都已关闭 IPv6，部分日本节点访问不同 Claude 站点时却回显不同的 IPv6。用户还在原 DNS 跟随订阅下看到部分节点出现香港、台湾等地的解析器。这次先在 Mac 上比较节点和转发方式，再把选定配置移到 Android，最后由用户用手机 Chrome 复测。

当时先确认 Claude 客户端和浏览器扩展已退出。节点初筛用独立的 Mihomo 实例，入选节点再经 Mac 实际 TUN 验收。命令只请求无凭据的公开诊断路径，浏览器测试使用独立的无账号会话。正在使用 Claude 时，可以依据已有记录整理或复核文档，主动探测留到会话结束后。

## 按实际出口选节点

选点时分别记录浏览器和目标的地址族、递归 DNS 的运营商和城市、各站点回显的来源 IP，以及该 IP 的商业 VPN 标记和滥用记录。比较 11 个节点名称时只得到 10 个不同的 IPv4。信誉按实际出口查询，分流仍要逐节点、逐目标验证。[CleanIP Claude 检测](https://cleanip.io/claude) · [Net.Coffee Claude 检测](https://ip.net.coffee/claude/) · [DNSLeakTest](https://www.dnsleaktest.com/)

| 当时的候选 | Net.Coffee 对实际出口的评价 | CleanIP 的 Claude 环境 | 选点依据 |
|---|---|---|---|
| 游戏节点 | 54 分，有滥用记录 | 用户测得 69 分，商业 VPN | 原配置下也曾得到三站同一 IPv4，信誉项较弱 |
| 最初选中的普通节点 | 85 分，无滥用记录，三张出口卡均标塞舌尔 | 69 分，商业 VPN，地区标日本 | 三张卡是同一个地址，两站的地区和 VPN 标签有分歧 |
| 另一条进入复测的节点 | 73 分，日本，无滥用记录 | 访客浏览器 72 分，商业 VPN | 三个主站和浏览器均为同一 IPv4，DNS 在东京 |
| 最终选用的节点 | 70 分，日本东京，无 VPN 或滥用标记 | 中文检测环境 97 分，Chrome 访客 100 分，均未标商业 VPN | 三站和浏览器同一 IPv4，CDN 入口为 NRT，两次 DNS 扩展测试只列东京 Cloudflare |

初选时漏读了 Net.Coffee 的国家字段，又把 CDN 的东京机房当成了两家数据库都标日本。回看原始字段后更正了推荐。早先对 CleanIP 的一次评分请求返回 403，当时没有取得该节点的商业 VPN 结果。比较两次报告时，先对齐目标回显的 IP、时间和评分栏目。最终节点在 CleanIP 单个 IP 查询页得 62 分，Claude 环境页还计入浏览器项目。配置决定请求从哪里出去，信誉记录由各站的数据库维护。

## 固定节点比较两种转发方式

用同一 SSR 节点访问 `claude.ai`、`api.anthropic.com`、`platform.claude.com` 各自的 `/cdn-cgi/trace`，每个目标的 TLS 主机名保持不变。SSR 可以把目标域名传给远端，远端仍可用 IPv6 访问目标。单改节点的 `ip-version: ipv4` 或单改 fake-ip 例外，本次都没有统一三个出口。[Mihomo v1.19.32 的 SSR 实现](https://github.com/MetaCubeX/mihomo/blob/v1.19.32/adapter/outbound/shadowsocksr.go)

在独立副本上，把 `dns.enhanced-mode` 设为 `normal`，让应用经 Clash DNS 得到真实 A 记录。常规加密 DNS 跟随手动选择组，节点入口另用引导 DNS。TUN 接管应用连接，开启嗅探及 `sniffer.parse-pure-ip`，从发往数值 IP 的连接中读取主机名用于匹配规则。全局和各启用协议的 `override-destination` 均设为 `false`，保留已解析的目标 IPv4。Mac 原有的业务直连及其 DNS 例外另行保留。[Mihomo 嗅探设置](https://wiki.metacubex.one/config/sniff/)

前置域名规则将 Claude 和验证依赖送入 `Claude-IPv4` 子规则。其第一条为 `IP-CIDR,0.0.0.0/0,手动选择组,no-resolve`，仅接纳入站已有 IPv4 的请求。下一条 `MATCH,REJECT` 仅在这组域名内生效。实际规则要引用本机存在的选择组。

| 客户端交给内核的目标 | 子规则 | 三个主站各自的结果 |
|---|---|---|
| 只有域名 | 要求已有 IPv4 | 三者均命中拒绝 |
| 只有域名 | 去掉 `no-resolve`，允许规则匹配时解析 | 三者可连，却分别回显三个不同的 IPv6 |
| 先通过本配置 DNS 查 A，再用所得 IPv4 连接，保留原 TLS 主机名 | 要求已有 IPv4 | 三者均返回 HTTP 200、同一 IPv4 和 JP / NRT |

Mac 实际 TUN 中核对到三个主站都走选定节点。换节点时曾出现浏览器 IPv4 已变、部分目标仍复用旧连接的情况。每轮使用新连接，前后核对订阅、手动组、末级节点及目标回显，排除切换过渡样本。订阅卡片的名称和说明只用于识别，候选节点还要出现在手动组的成员列表里。

## DNSLeakTest 与目标域名

DNSLeakTest 查询随机的 `*.test.dnsleaktest.com`。配置里另有 `dnstest.dev`，它的子域名用于 Cloudflare Turnstile 验证，部分探测查询失败也属于正常流程。交付配置保留该域名的 IPv4 连接规则，访问 DNSLeakTest 检测接口时实测命中默认 `MATCH`。DNSLeakTest、CleanIP、Net.Coffee 均未添加检测站专用规则或 DNS 策略。[Cloudflare Turnstile 排障说明](https://developers.cloudflare.com/cloudflare-challenges/troubleshooting/challenge-solve-issues/)

原域名转发路径下，有一条候选节点的六轮测试列出 24 个标为香港的 Google 解析器。经候选配置的 DNS 再测六轮，只列出东京 Cloudflare。遇到地理标签异常时，记录运营商和查询路径，再判断是否存在本地 DNS 旁路。

用 Mac 隔离内核运行最终 Android 配置时，DNSLeakTest 六轮 36 次随机查询见两个东京 Cloudflare 解析器。去掉 `dnstest.dev` 子规则条件的对照样本另跑六轮，见一个东京 Cloudflare 解析器。另查三个主站本身，每个 A 查询都发往配置中的 Cloudflare DoH，内核的 DoH 连接经同一手动节点。

## 手机复测

Android 文件以本次已验收的 Mac 副本为底稿，保留真实 A 记录、目标 IPv4 子规则和手动组，按手机需求处理直连 DNS。macOS 的接口、TUN 段及桌面业务直连规则留在电脑端，手机由 Clash Meta 的 Android VPN 接管流量。

最初手机能访问普通站点，CleanIP 的几个 Claude 主站却只显示耗时，Net.Coffee 的 Claude 探针也失败。该版 CleanIP 的备用图片探测也能显示“可连接”，判读时要看到每个主站实际返回了 IP。手机原先开启了 Clash Meta 的“系统代理”，它为 VPN 附加 HTTP 代理，浏览器可直接把域名交给代理。这种入站在同配置的对照中触发了上述拒绝条件。

| 证据来自哪里 | 观察到的结果 |
|---|---|
| Mac 隔离运行手机配置，Mihomo v1.19.32 | CleanIP 当期列出的 17 个目标逐个访问公开诊断路径，均返回同一 IPv4、JP / NRT。三个主站的 AAAA 查询均为空 |
| 用户在手机 Chrome 上复测 | 关闭 Clash Meta 的附加 HTTP 系统代理后，三主站显示同一 IPv4，浏览器未探测到 IPv6，DNSLeakTest Extended 显示东京 Cloudflare |

手机原有的 DNS 劫持、DNS 增强模式覆写及两个系统 VPN 保护开关均符合方案。重发的 Android 文件只增补了手机操作注释，实际改变转发方式的是客户端开关。[Android 操作手册](android.md#clash-meta)

## 两个容易误判的现象

- **Google 日本首页跳到 `google.cn/m`。** 使用手机浏览器标识逐跳查看响应，`google.co.jp` 和 `www.google.co.jp` 先后返回 301，`www.google.com` 返回指向 `www.google.cn/m` 的 302，最后一跳返回 404。各跳均经选定代理。先核对每跳的 `Location` 和代理链，再判断是否命中直连。同节点访问日文搜索首页返回 200。[当时验证的日文首页](https://www.google.com.hk/webhp?hl=ja&gl=JP)
- **Mac 上 CleanIP 提示 STUN 无应答。** 本机回环 STUN 服务对绑定请求作出了应答，Chrome 的两个 WebRTC 端点也通过 UDP 数据通道完成了收发。旧、新两份配置各搭配两个节点，四组 HTTPS 对照均成功，五个公网 STUN 主机名在每组均无应答。浏览器只取得本地主机候选，CleanIP 将“真实 IP 暴露”列为未计分。记录为“公网 STUN 路径超时，公网候选未取得”，具体丢包位置仍未知。此前对旧配置的另一次观察来自手机，跨设备结果应分别记录。用户决定保留现有 WebRTC 设置，停止排查。
