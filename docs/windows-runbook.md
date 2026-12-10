# Windows 本机 Agent 配置与 DNS 排查

适用于 Chrome、Clash Verge Rev 和 Mihomo。Agent 从第 1 步核对现状。只有原生订阅时按[首次配置手册](manual-setup.md)生成候选，已有本设备的完整 YAML 时直接校验。界面名称参考 Verge Rev 2.4.3。Agent 在本机查实际内核、配置与连接，用户负责[浏览器验收](../README.md#网络检测入口)。

## 1. 记录原值，保留可切回的网络

1. 完成或退出这台电脑上的 Claude 网页、Desktop、Code、扩展及计划任务。尚未安装客户端或扩展的电脑可以直接做网络验收。Chrome 曾登录过旧账号时，按实际范围从「所有网站数据和权限」清理 Claude 站点数据。检测使用无登录状态的浏览器。若正靠向日葵远控这台电脑，等有本机操作条件时再切换。
2. 在「订阅」记下正在用的配置，在「代理」记下手动组和末级节点。在私有本地目录备份相关订阅、全局和单订阅覆写、GUI 配置与当前生成配置。记下系统代理/PAC、TUN、严格路由、IPv6、端口、Windows 活动适配器的 DNS 原值以及 Codex 等应用正在使用的代理端口。先把恢复步骤留在本地。
3. 已有候选时，用本机安装版本的内核作文件校验。在设置中打开「内核目录」找实际的 Mihomo 程序，在「配置目录」找到 GeoData。把需要的 GeoData 复制到独立临时目录。PowerShell 执行 `& $Core -t -d $TestData -f $Candidate`，三个变量分别填写实际程序、临时目录、候选文件的完整路径；`$LASTEXITCODE` 应为 0。然后在订阅页新建本地配置或拖入文件。原远程订阅、旧本地副本和既有全局规则分别保留。[Clash Verge 本地配置导入](https://www.clashverge.dev/guide/profile.html#本地配置)
4. 查看下表并选定配置。真实 IPv4 版本在本地获取 A 记录，再经 TUN 连接数值目标。浏览器若使用仅传域名的显式 HTTP 代理，可能触发 Claude IPv4 子规则的 `MATCH,REJECT`。代理端口仍可供有明确需要的其他应用使用。[两种入站的实测对照](ipv4-egress-case.md)

## 2. 导入后还要看的开关

同时保留 Game 日本备用和 Large 日本04 主用时，两张卡片共用下表里的 TUN、严格路由和 Chrome 设置。各自的 DNS 增强模式随卡片加载。[主用和备用切换表](subscription-update.md#切换主用和备用)

| 到哪里看 | 此方案的目标 | 怎么知道已生效 |
|---|---|---|
| 首页 → 代理模式；代理 → 手动组 | 规则模式，固定到选定节点 | 从组逐级看到实际节点；现有缓存可能覆盖文件的第一项 |
| 设置 → 系统设置 → 虚拟网卡模式 | TUN 开，若系统要求安装服务或授权，使用客户端提供的服务模式/UAC | 首页显示已启用；Windows 中出现相应虚拟适配器；连接页能看到测试请求的入站及末级节点 |
| 虚拟网卡模式旁小齿轮 | 自动设置全局路由开；Windows 的多网卡 DNS 保护使用「严格路由」开，保存。自动选择出口和已有可用堆栈先沿用 | 重新打开对话框核对，再到「当前配置」查 `tun.enable`、`auto-route`、`strict-route` 和 `dns-hijack`。多网卡环境核对实际出口 |
| 设置 → 系统代理；Windows 设置 → 网络和 Internet → 代理 | 真实 IPv4 的 Chrome 验收用 TUN，关闭显式系统代理，核对手动代理与 PAC；切换前保留其他应用所需入口 | 设置页开关与 Windows 实际代理值分别查看。首页页签的选中颜色只能表明当前正在看哪个页签 |
| 设置 → Clash 设置 → DNS 覆写；高级设置 → 当前配置 | 使用订阅自己的 DNS 时，关闭会替换它的 GUI DNS 覆写。常规加密 DNS 绑定实际手动组，节点引导 DNS 独立，授权的业务才有直连 DNS 策略 | 在合并结果核对 `dns.nameserver`、`proxy-server-nameserver`、`nameserver-policy`、`direct-nameserver`、`fallback` 及增强模式。DNS 跟随版用 `fake-ip`，本仓库真实 IPv4 版用 `normal` |
| Chrome → 设置 → 隐私和安全 → 安全 → 使用安全 DNS | 本方案关闭，让常规查询经过系统和 Clash。检查实际使用的资料；关闭接管代理的扩展 | 在该资料及无扩展访客会话比较。若设置受管理，可查看 `chrome://policy` 的 DNS/代理策略 |
| 设置 → Clash 设置 → IPv6 | 若要明确让内核禁用 IPv6，关闭主开关，再查生成配置的顶层 `ipv6` 和独立的 `dns.ipv6`。Verge 主开关及启用的 DNS 覆写都可能影响合并结果 | 分别检查 DNS 监听端的 AAAA、物理网卡和公网 IPv6 字面地址。本机曾在主开关开启时测得 CleanIP 未检出 IPv6。由该次观察无法判断订阅与 GUI 的优先级 |
| 订阅 → 全局覆写；连接 | 自选业务如已有全局进程直连，可保留对应的精确域名/DNS 规则 | 自然使用该应用时查看进程、命中规则和 DIRECT；Claude 及验证依赖应走选定组。不要把整个 Chrome 加入直连 |

若启用严格路由影响企业 VPN、虚拟机或内网 DNS，先恢复这一项的原值，再按具体网卡、域名和业务定位。Windows 的严格路由会用防火墙规则限制多网卡 DNS；`any:53` 默认匹配 UDP 53。DNS 的 TCP 53 和浏览器内置 DoH 是另外的路径。网卡名由各系统生成，Mac 的 `utun…` 不能用作 Windows 的模板。[Mihomo TUN](https://wiki.metacubex.one/config/inbound/tun/#strict-route) · [Clash Verge Windows 排障](https://www.clashverge.dev/faq/windows.html)

## 3. DNS 出现本地运营商时

1. 固定同一配置、网络和节点。跑一次 DNSLeakTest **Extended**，记下时间、运营商和地区；再看 Net.Coffee DNS 或 CleanIP 的解析器明细。网页出口显示日本而 DNS 同时出现运营商和预期公共解析器时，记录两条路径的迹象。[DNSLeakTest](https://www.dnsleaktest.com/) · [Net.Coffee DNS](https://ip.net.coffee/dns/) · [CleanIP](https://cleanip.io/claude)
2. 确认 TUN/自动路由开启。严格路由若关闭，**本轮只打开严格路由并保存**，同一 Chrome 资料重跑 Extended 和另一站；记下旧、新结果和实际出口。若仍出现运营商，在界面「当前配置」查看最终 `tun.strict-route` 和常规 DNS 上游。若某项恢复了旧值，查全局/单订阅覆写和 GUI 保存状态。
3. 若仍异常，在原生 PowerShell 查看启用的接口、DNS 与默认路由，核对多网卡、其他 VPN、公司 DNS 策略和路由器地址。Windows 设置中显示 DHCP 提供的 DNS 只是配置来源；它是否参与本轮查询要看测试结果与实际路径。可用 `Get-DnsClientNrptPolicy -Effective` 查看名称解析策略（如系统支持）。保持用户已有业务设置，一次只改一项。

   ```powershell
   Get-NetAdapter | Where-Object Status -eq 'Up' | Format-Table ifIndex,Name,Status
   Get-DnsClientServerAddress | Where-Object { $_.ServerAddresses.Count } | Format-Table InterfaceAlias,AddressFamily,ServerAddresses -Wrap
   Get-NetRoute -DestinationPrefix '0.0.0.0/0','::/0' | Format-Table ifIndex,InterfaceAlias,DestinationPrefix,RouteMetric
   Get-NetIPAddress -AddressFamily IPv6 | Format-Table InterfaceAlias,IPAddress,AddressState
   ```

4. 区分查询对象。在「连接」/日志查三个实际目标、对应的加密 DNS 上游与末级节点。已授权的直连业务可以用国内上游，节点握手也可以单独引导解析。若随机检测域名也走了这些上游，查过宽的 DNS 例外、fallback 或系统查询旁路。不要给测速域名单独添加代理规则。每轮只保留必要的时间、进程、域名、规则和代理链。

**实机对照，2026-12-02。** 用户提供的 Windows 截图中，Verge 2.4.3 / Mihomo 1.19.15，TUN 和自动路由已开，GVisor、`any:53`，规则模式；系统代理与 GUI DNS 覆写关闭。Chrome 安全 DNS 已关。Net.Coffee 列出 1 个东京 Cloudflare 和 9 个中国移动解析器，另外两个站也出现中国移动。用户在同一节点只开启严格路由，报告 DNS 不再显示泄露；当时 Clash IPv6 仍开着。记录支持这台机器的修复操作，具体发起旁路查询的网卡尚未定位。

## 4. 浏览器与终端分别验收

用无登录状态 Chrome 打开 IPinfo，记下网页 IPv4、国家和 ASN。CleanIP 要看到三个目标**分别实际回显的地址**并和浏览器 IPv4 对比；Net.Coffee 核对分流，Extended 看完整解析器列表；WebRTC 另查是否出现意外的运营商公网候选。无可用候选时记为“未取得 UDP 出口”。[IPinfo](https://ipinfo.io/) · [CleanIP](https://cleanip.io/claude) · [Net.Coffee](https://ip.net.coffee/claude/) · [WebRTC 检测](https://ip.net.coffee/webrtc/)

需要独立对照时，可选用 IPinfo.CV 复核浏览器出口的地区和网络归属，或用 BrowserLeaks DNS 复核 Extended 列出的解析器和运营商。[IPinfo.CV](https://ipinfo.cv/claude-ai-check) · [BrowserLeaks DNS](https://browserleaks.com/dns)

在 Windows 原生 PowerShell 运行。使用系统自带的 `curl.exe`，`-q` 忽略个人 curl 配置，`--noproxy '*'` 跳过显式 HTTP 代理，TUN 继续工作。每个站点都要收到成功响应与自己的 `ip`、`loc`、`colo`。只有头部 `CF-Ray` 时可记录后缀；403/挑战页、字段缺失时记录实际状态。CDN 城市会变化。把同时段的请求与「连接」里的末级节点配对。

```powershell
foreach ($site in 'claude.ai','api.anthropic.com','platform.claude.com') {
    $site
    Resolve-DnsName $site -Type A -DnsOnly | Select-Object Name,Type,IPAddress
    Resolve-DnsName $site -Type AAAA -DnsOnly | Select-Object Name,Type,IPAddress
    curl.exe -q --noproxy '*' -4 -fsS --connect-timeout 5 --max-time 12 "https://$site/cdn-cgi/trace" | Select-String '^(ip|loc|colo)='
}
```

`Resolve-DnsName` 查询系统解析路径。假 IP 模式可给出映射地址，`normal` 模式可给出真实 A。成功响应且无 AAAA 才能记“未返回 IPv6 地址”，解析超时另记。要核对内核真实 DNS，可用现有授权本地控制器的 `/dns/query` 或内核 DNS 记录，人工请求公共 DoH 只是独立对照。保持控制器原有权限和监听范围。

```powershell
curl.exe -q --noproxy '*' -6 -sS -o NUL -w 'HTTP %{http_code}\n' --connect-timeout 5 --max-time 10 --resolve 'one.one.one.one:443:[2606:4700:4700::1111]' https://one.one.one.one/cdn-cgi/trace
curl.exe -q --noproxy '*' -6 -sS -o NUL -w 'HTTP %{http_code}\n' --connect-timeout 5 --max-time 10 --resolve 'dns.google:443:[2001:4860:4860::8888]' https://dns.google/
```

本次用户报告三个目标为同一 IPv4、JP/NRT，两条 IPv6 请求均为 curl (7)、HTTP 000，在连接阶段失败。判定时配合同轮 IPv4 成功、适配器地址及路由。若 IPv6 请求建立了 TCP/TLS 或收到 HTTP 响应，继续检查物理出口。按微软指引保留 Windows IPv6 协议栈和虚拟接口；“优先 IPv4”仍允许 IPv6 连接。需要系统级限制时应按实际联网接口和业务制定可恢复的出站策略，复核局域网/企业 VPN 并重跑数字地址探针。该次结果只覆盖所测网络和地址；换网、增加适配器或内核退出后的行为单独验收。[Microsoft IPv6 指引](https://learn.microsoft.com/en-us/troubleshoot/windows-server/networking/configure-ipv6-in-windows)

## 5. 公网 IPv6 仍可连时的可选限制

**只有实测发现公网 IPv6 仍可用，且希望限制该上网接口时**，先核对实际 IPv4 节点和活动物理网卡。个人双栈网络可以保留 Windows 协议组件，在该接口对目前常见的公网单播范围设置出站规则。下面的规则会影响该接口上所有应用访问 `2000::/3`，只适用于已经确认不依赖该段 IPv6 的网络。公司 VPN、IPv6-only/NAT64 网络或必须访问此范围的内网，应先和网络管理员核对。前面两个字面地址已经无法连接时无需为了得出同一结果再执行。

在**管理员 PowerShell**中运行。按实际网卡名创建一条独立规则，并将打印出的规则 ID 抄到离线回滚记录。

```powershell
Get-NetAdapter -Physical | Format-Table Name,Status,ifIndex
$nic = Read-Host '输入已核对的实际上网物理网卡名'
if ($nic -notin (Get-NetAdapter -Physical | Where-Object Status -eq 'Up').Name) { throw '请先核对活动物理网卡' }
$ruleName = 'Clash-IPv6-' + [guid]::NewGuid().ToString()
New-NetFirewallRule -Name $ruleName -DisplayName "Clash IPv6 ($nic)" -Direction Outbound -Action Block -RemoteAddress '2000::/3' -InterfaceAlias $nic -Profile Any -ErrorAction Stop | Out-Null
$ruleName
Get-NetFirewallRule -PolicyStore ActiveStore -Name $ruleName | Format-Table Name,Enabled,Direction,Action
```

复测 IPv4、两个 IPv6 字面量、业务直连及局域网；检查实际路由确实走该接口。此规则只覆盖列出的前缀与物理接口，不覆盖全部 IPv6 地址或其他 VPN/新网卡。同一管理员窗口用 `Remove-NetFirewallRule -Name $ruleName` 撤销自己创建的这一条。以后要撤销时，可在“高级安全 Windows Defender 防火墙 → 出站规则”按保存的规则名称和接口逐项核对，再移除对应条目。[Windows 防火墙出站规则参数](https://learn.microsoft.com/powershell/module/netsecurity/new-netfirewallrule)

## 6. 回滚与登录顺序

主备两张新卡片均通过验收后，可以在「订阅」中直接删除已停用的旧本地卡片。保留用于取得更新的原生远程订阅、当前主备卡片和这对文件的维护基线。Verge 2.4.3 删除卡片时也会移除它在配置目录中的 YAML 和关联的单卡覆写。若以后仍想恢复旧版，可提前将这些文件另存到私有目录，并在回滚记录中写下重新导入的位置。[Verge 2.4.3 删除卡片的实现](https://github.com/clash-verge-rev/clash-verge-rev/blob/v2.4.3/src-tauri/src/config/profiles.rs#L282-L346)

切回记录的旧本地或远程配置和末级节点，再恢复 TUN、严格路由、系统代理/PAC、端口、Chrome 及改过的系统设置；复查 IPv4 与需保留的业务。把无法取得的证据写成“未验证”。首次准备按[手机手册](android.md)独立验收手机，再由用户安装、登录、核对订阅；最后回电脑复核网络并登录。已有手机和账号可以沿用。维护这台 Windows 电脑时只做本设备的网络验收。

## 交给 Windows Agent 复测

这段指令给能操作该 Windows 电脑的 Agent。若文件在另一台电脑生成，先通过私有渠道交接 Windows 子目录。

```text
请读本仓库的 AGENTS.md、docs/windows-runbook.md 和 docs/subscription-update.md。我授权你在这台 Windows 上复测我提供的两个本地 YAML。

1. 确认本机没有正在使用的 Claude 会话或依赖本次切换的远控。记下当前订阅、节点和回滚步骤。用已安装的 Windows Mihomo -t 分别校验两个文件，再导入为两张新卡片。保留原订阅和已有的业务直连及 DNS 规则，包括本机已配置的 Typeless、向日葵例外。
2. 逐项读取实际设置。目标是规则模式，TUN、自动路由和严格路由开启，Chrome 安全 DNS、显式系统代理/PAC 和会替换订阅 DNS 的覆写关闭。若有差异，记录具体项。保持 Windows 系统 IPv6 原设置。
3. 依次验证 dns-follow.yaml 和 ipv4.yaml，选点以我的配置和更新报告为准（海豚湾案例分别为 Game 日本、Large 日本04）。每次核对当前配置的增强模式（分别为 fake-ip 和 normal）、有效严格路由和实际末级节点。若经过嵌套代理组，查清完整选择链。
4. 每版都用新连接，按本手册第 4 节复测三个目标各自的 HTTPS trace 和两个 IPv6 字面地址。每张卡的终端和连接表查完后，保持卡片及节点，发我 CleanIP、Net.Coffee、DNSLeakTest Extended 的链接，等我反馈这张卡的浏览器结果再切下一张。未取得的项目写「待测」。保持严格路由，验收期间保持 Claude 退出。
5. 每版一行记录内核版本及校验、增强模式、严格路由、末级节点、三个 HTTP 状态、是否同一 IPv4、loc/colo、浏览器 IPv6、两个 IPv6 探针和 DNS 运营商/地区。分别注明终端实测和我反馈的结果。最终启用我指定且已通过的主用卡，若有故障按记录恢复。订阅凭据及完整日志留在本机。
```
