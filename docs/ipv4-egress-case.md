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

## 12 月 2 日的双版本对照

用保存的同一组原生更新前后快照，同时生成 Windows 的 Game 日本备用版和 Large 日本04 主用版。两份候选均写入 Windows 实机验证过的 `tun.strict-route: true`，沿用该机的业务域名直连和 DNS 例外。按节点名对齐后，两份的完整节点数据均来自新版原生，有序规则和各自模板一致。同一输入重跑得到逐字节相同的两份 YAML。用 Mihomo 1.19.15（与该 Windows 的版本号相同）及 1.19.32 的 **macOS 构建**，两份均通过禁止联网的静态校验。另在临时副本模拟 Game 首选下线，更新器报错，本轮没有产出任何候选。

随后在 Mac 上逐份启动独立的 1.19.15 实例，用新缓存和回环端口，关闭实例自身的 TUN，绑定物理出口。请求先向该实例的 DNS 监听端查询 A，再将返回的数值地址交给该实例的 SOCKS 入站。HTTPS 保留目标域名及 TLS 验证。另用显式 HTTP 代理只传域名，作为手机当初故障的对照。三个目标都是各自的公开 trace，连接记录核到了对应末级节点。DNSLeakTest 使用其 Extended 流程的六轮、每轮六个随机域名，记录该站返回的递归解析器。

| Windows 候选在 Mac 隔离实例中的结果 | DNS 返回的 A → 三个目标 | 显式 HTTP 代理只传域名 | DNSLeakTest 返回的解析器 |
|---|---|---|---|
| Game 日本，DNS 跟随 | 取得 fake-ip 映射。三站均 HTTP 200，同一 IPv4，JP / NRT | 三站均 HTTP 200，仍是该节点的同一 IPv4 | Google，日本 27 个、美国 6 个 |
| Large 日本04，IPv4 出口优化 | 取得真实 A。三站均 HTTP 200，同一 IPv4，JP / NRT，与 Game 的出口不同 | 三站均命中拒绝，未取得 HTTP 响应 | Cloudflare，东京 2 个 |

两份文件的常规 DoH 都绑定手动组，检测站本轮所见的递归解析器却不同。fake-ip 路径允许代理远端按域名转发。单凭解析器名单无法还原每一次远端解析。两轮都未列出中国移动。Windows 多网卡下的严格路由、Android VPN 接管和实际浏览器结果仍由各设备验收。[切换主用和备用](subscription-update.md#切换主用和备用)

同轮另外检查了 **Mac 正在使用的 Large 日本04 和实际 TUN**。三站均返回 HTTP 200、同一 IPv4、JP / NRT，Cloudflare 和 Google 两个公网 IPv6 字面地址均在建连阶段失败。对三个域名，本机 DNS 监听端的 AAAA 查询均成功返回空答案，系统查询只列 IPv4。控制器的 `/dns/query` 却均能查到上游 AAAA。判断应用实际取得的地址，要看应用所用的解析路径。[macOS 无账号验收](macos-runbook.md#5-不登录账号的网络验收)

### Windows 真机验收

据用户回传的 Windows 复测报告，两张新卡片均与导入文件一致，分别通过本机 Mihomo v1.19.15 的 `-t` 校验，退出码均为 0。两轮共用规则模式、TUN、自动路由和严格路由。Chrome 安全 DNS、系统 HTTP 代理、PAC 和 Verge DNS 覆写均关闭。

| 本地卡片 | 生效的增强模式与末级节点 | 三个目标各自的 trace | DNSLeakTest Extended |
|---|---|---|---|
| `dns-follow.yaml`（备用） | `fake-ip`，Game 日本 | 均 HTTP 200、JP / NRT，本轮同一 IPv4 | Google，日本和美国，未见中国移动 |
| `ipv4.yaml`（主用） | `normal`，Large 日本04 | 均 HTTP 200、JP / NRT，本轮同一 IPv4 | 2 个 Cloudflare 解析器，均在日本，未见中国移动 |

每轮都在 Mihomo 连接表逐条核对了 `claude.ai`、`api.anthropic.com` 和 `platform.claude.com` 的 TUN 连接。CleanIP 两轮均未探测到浏览器 IPv6，Cloudflare、Google 两个公网 IPv6 字面地址均返回 curl 7 / HTTP 000，TCP 连接未建立。Windows 的解析器记录只到国家，城市待核。验收结束时主用为 `ipv4.yaml` 和 Large 日本04，原订阅、全局规则及 Typeless、向日葵的直连和 DNS 策略均已保留。

对照留存的两份 Windows 交付文件，12 月 1 日旧版写的是 `tun.strict-route: false`，12 月 2 日新版写的是 `true`。新版还同步了两个节点显示名称及相关组的成员列表。两份的 DNS、嗅探、IPv4 子规则和全部 2,374 条有序分流规则相同，主手动组的三个候选及首选 Large 日本04 也相同。

## 2026 年 12 月 10 日原生订阅重组后的 Mac 复测

本轮真实原生从 120 条内联节点变为 114 条，新增 2 条，移除 8 条，其余 112 条同名记录都有变化。代理组从 14 个变为 18 个，有序规则从 2,473 行变为 245 行，并引入 22 个远程规则集。主用节点由 SSR 换为 AnyTLS，备用仍为 SSR。原生的新组名和界面与旧派生卡不同。

普通更新按设计停在 provider 检查。核对新旧原件后，选择只导入新的内联节点池，保留每端旧卡片的分组、规则和 DNS。三端六份候选都通过 Mac 上 Mihomo 1.19.32 的离线校验。逐份检查，114 条节点记录与新原生一致，IPv4 版的固定三节点和业务规则保留。只给每端四份 YAML 重算，六份都与使用选点文件和上轮报告的结果逐字节一致。[这类更新的操作步骤](subscription-update.md#原生代理组或规则大改时)

Mac 的隔离实例绑定物理出口，通过各自的 DNS 查询 A，再将数值地址交给 SOCKS 入站。三站逐条配对连接表与无账号 trace，核实末级节点。DNSLeakTest 按 Extended 的六轮、每轮六个随机域名运行。

| Mac 候选 | 三个站看到的出口 | Extended 看到的解析器 |
|---|---|---|
| IPv4 出口优化 · Large 日本04 | 配对的三条连接均 HTTP 200、JP/NRT、同一 IPv4，命中 IPv4 子规则。另一轮有一次 TLS 建连失败，同站后续新连接成功 | 2 个东京 Cloudflare |
| DNS 跟随 · Game 日本 | 三站均经预定节点，均回显 `loc=JP`、`colo=NRT`。多轮中有站点回显 IPv6，符合本轮日本地区预期，未达到同一轮三站同一 IPv4 的目标 | Google（日本、美国）及东京 Cloudflare |

固定同一个 Game 节点，用 IPv4 版的数值目标路径作对照，三站在该轮回显同一 IPv4。两份配置的 DNS 监听端对三个主站的 AAAA 查询都成功返回空答案，远端按域名转发时仍能使用 IPv6。这一轮覆盖 Mac 隔离内核。Mac 日用 TUN 和浏览器、Windows、Android 的本轮结果需分别记录，12 月 2 日的 Windows 记录对应旧版。

随后在三端 IPv4 卡的手动组末尾各追加 Game 日本，保留 Large 日本04 为首选。六份候选均通过 Mac 上 Mihomo 1.19.32 的静态校验，再用相同原生快照运行一次，六份 YAML 逐字节重现。在 Mac 的隔离内核加载四节点卡后，确认默认选中 Large 日本04，再通过该实例的手动组选择 Game。三个主站的连接表均显示经 Game 命中 IPv4 子规则，各站均返回 HTTP 200、同一 IPv4、JP/NRT。DNSLeakTest Extended 六轮列出一个东京 Cloudflare 解析器。[四节点卡的选点与维护](subscription-update.md#切换主用和备用)

## 两个容易误判的现象

- **Google 日本首页跳到 `google.cn/m`。** 使用手机浏览器标识逐跳查看响应，`google.co.jp` 和 `www.google.co.jp` 先后返回 301，`www.google.com` 返回指向 `www.google.cn/m` 的 302，最后一跳返回 404。各跳均经选定代理。先核对每跳的 `Location` 和代理链，再判断是否命中直连。同节点访问日文搜索首页返回 200。[当时验证的日文首页](https://www.google.com.hk/webhp?hl=ja&gl=JP)
- **Mac 上 CleanIP 提示 STUN 无应答。** 本机回环 STUN 服务对绑定请求作出了应答，Chrome 的两个 WebRTC 端点也通过 UDP 数据通道完成了收发。旧、新两份配置各搭配两个节点，四组 HTTPS 对照均成功，五个公网 STUN 主机名在每组均无应答。浏览器只取得本地主机候选，CleanIP 将“真实 IP 暴露”列为未计分。记录为“公网 STUN 路径超时，公网候选未取得”，具体丢包位置仍未知。此前对旧配置的另一次观察来自手机，跨设备结果应分别记录。用户决定保留现有 WebRTC 设置，停止排查。
