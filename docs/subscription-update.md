# 不使用 AI 的定期订阅更新

选择本地代码转换。相同输入可以重算、逐字段核对，并用自己的内核验证。供应商能改节点、规则、协议乃至实际出口，文件通过检查仍需设备实测。

**更新失败时**，先用本轮真实快照检查差异。给网页版 ChatGPT 的材料可以从结构统计和报错开始，需要逐字段比较时再附四份真实文件的脱敏副本。[结构检查](#原生代理组或规则大改时) · [可复制的排障提示词](chatgpt-update-repair.md)

## 第一次留好基线

从同一设备和供应商取三份**订阅卡片源文件**，在用户自己的本地目录放下表中的文件。Windows 可选用户目录下不经云盘同步的文件夹，Mac 亦然。Mac、Windows、Android 分目录。普通远程订阅的「更新」只更新原生，两个本地派生版各自独立。

| 私有文件 | 从哪里取得 |
|---|---|
| `native-before.yaml` | 点击更新**之前**，复制原生订阅卡片引用的 YAML。若有自动更新，先保存与定制版对应的快照 |
| `dns-follow.yaml` | 当前已验收的 DNS 跟随本地订阅原件（fake-ip） |
| `ipv4.yaml` | 当前已验收的真实 IPv4 本地订阅原件（normal、sniffer 和子规则） |
| `native-after.yaml` | 复制本轮实际拉取成功的原生卡片源文件。用供应商的新地址重新导入时，取新卡片的源 YAML |
| `selections.json`（可选） | GUI 保存的实际选点可能优先于 YAML 首项。两者不同时按下面示例记录 |
| 上轮的 `report.json`（已有则保留） | 核对旧原生的 SHA256 和设备归属，继承各版本的固定节点名单。首次建基线时可省略 |

正在使用的客户端和远程任务应先结束，再在对应设备更新或切换。验收后保留整个输出目录，包括 `report.json`。下次补上新原生订阅卡片的 `native-after.yaml`。已经更新而基线遗失时，先找私有备份。缺少可信基线时，重新建副本，逐项恢复并复核已有规则、组及选点，再留好基线。[首次生成](manual-setup.md)

本地 JSON 可以记录两份文件各自的首选。下面是占位示例，填写时从本机手动组复制**完整名称**，包括空格、表情及节点名的后缀。随私有候选已有选点文件时直接沿用。未列出的组保留其文件第一项。

```json
{
  "dns-follow": { "手动组全名": "Game 日本节点全名" },
  "ipv4": { "手动组全名": "Large 日本04 节点全名" }
}
```

## 每次运行

从项目根目录运行，依赖安装见[人工指南](manual-setup.md)。在 Verge「设置 → 内核目录」找到随附程序，或在任务管理器对实际运行的 Mihomo 打开文件位置；「配置目录」中找当前的 `Country.mmdb` 等地理数据。指向这两个真实位置，不使用 GUI 程序充当内核。macOS 可在 Finder 对 Clash Verge 应用“显示包内容”，查看 `Contents/MacOS`。已有 Python 环境后，转换本身使用本地输入。

Windows PowerShell：

```powershell
$Work = Read-Host '保存四个 YAML 的私有目录'
$Core = Read-Host 'Mihomo 可执行文件的完整路径'
$Geo = Read-Host '保存 Country.mmdb 等数据的目录'
& .\.venv\Scripts\python.exe scripts/refresh_profiles.py $Work --platform windows --core $Core --geo-dir $Geo --require-both
if ($LASTEXITCODE -ne 0) { throw '本次没有生成候选，请查看上方原因。' }
```

macOS 终端（将三个路径替换为实际位置）：

```sh
.venv/bin/python scripts/refresh_profiles.py "$HOME/ClaudeNetwork" --platform mac --core '/实际路径/verge-mihomo' --geo-dir '/实际路径/Clash 数据目录' --require-both
```

两份都要维护就保留 `--require-both`。缺少任何一份、首选节点下线或任一内核校验失败，整批停止，旧卡片仍可用。有意只维护一种的设备可以省略此参数，只放那一种模板。

`--platform` 填**要导入配置的设备**。例如，在 Mac 上给手机生成时填 `android`。上轮报告已记录平台时，工具会沿用并核对。首次使用没有平台记录的旧基线时，显式填写才能启用该设备的检查。

成功时打印一个新 `candidates-…` 目录。在 `report.json` 的 `profiles` 下确认有 `dns-follow` 和 `ipv4` 两项，看各自的 `selections`、规则数、文件 SHA256 以及本轮节点变动数。把两份 YAML 各自导入为**新的本地配置**，保留旧卡片。若后来改过派生规则或 GUI 选点，先同步回私有工作副本，再做下次更新。

## 一次生成三端配置

三端使用同一份原生订阅时，在一台电脑上加 `--all-platforms`，一次生成六份 YAML。更新器只读取顶层的一个 `native-after.yaml`，Mac、Windows、Android 分别沿用自己的两份模板和选点。每个平台输出 `dns-follow.yaml`（本例首选 Game 日本）和 `ipv4.yaml`（本例首选 Large 日本04）。

在私有目录下放好 `mac`、`windows`、`android` 三个子目录。每个子目录使用对应设备上轮输出的 `native-before.yaml`、两份派生 YAML、已有的 `selections.json` 和 `report.json`。第一次建基线可使用旧版工具的文件和报告。将本轮最新的原生卡片另存为这三个目录旁边的 `native-after.yaml`。从项目根目录执行。

**在 Mac 上生成六份。** 将三个路径换成本机实际位置。

```sh
.venv/bin/python scripts/refresh_profiles.py '/实际路径/三端私有目录' --all-platforms --core '/实际路径/verge-mihomo' --geo-dir '/实际路径/Clash 数据目录'
```

**在 Windows 上生成六份。** 在 PowerShell 中执行。

```powershell
$Work = Read-Host '三端私有目录的完整路径'
$Core = Read-Host 'Mihomo 可执行文件的完整路径'
$Geo = Read-Host '保存 GeoData 的目录'
& .\.venv\Scripts\python.exe scripts/refresh_profiles.py $Work --all-platforms --core $Core --geo-dir $Geo
if ($LASTEXITCODE -ne 0) { throw '三端更新未完成，请查看上方原因。' }
```

成功时只打印一个新的 `candidates-…` 目录，里面有 `mac`、`windows`、`android` 三个子目录。六份全部通过 Mihomo 静态校验、输入复核也通过后，才交付整个目录。少一端、内核拒绝某一份或验证期间源文件有改动，本次都不会产生可分发的一半成果。只需维护一台设备时，前面的单平台命令仍然可用。

各设备独立验收后，把整个输出目录留作下一轮基线。下次只需在它的顶层补入更新后的 `native-after.yaml`，对它运行相同命令。每端的报告会带上平台、原生快照的 SHA256 和固定组记录，便于发现错用目录，并在后续节点增减时保留固定名单。

如果某端报错，先检查提示里的设备和文件名。Windows 两份模板都应启用 TUN、自动路由和严格路由。Mac 两份模板启用 TUN 和自动路由，严格路由沿用本机验收值。Android 由系统 VPN 接管，模板应关闭桌面 TUN 和追加系统 DNS。上轮报告损坏时，从私有备份取回同一轮完整的设备目录，再重新运行。

**2026 年 12 月 2 日离线复验。** 同一份原生快照相对旧版新增、移除各 3 个节点。使用 Mihomo 1.19.15 和 1.19.32 的 macOS 构建，在禁止联网的环境中分别校验六份输出。六份均与各端留存的配置逐字节一致，其中 Windows 两份与当天真机验收的导入文件一致。把整批输出用作下一轮基线，原生内容相同时，六份 YAML 均可原样重现。[Windows 真机验收记录](ipv4-egress-case.md#windows-真机验收)

## 切换主用和备用

本例的 Windows 主用是 **IPv4 出口优化版 + Large 日本04**，备用是 **DNS 跟随版 + Game 日本**。在「订阅」切整张卡片，再到「代理」核对实际末级节点。IPv4 版的手动组只保留三个候选，Game 在另一个配置里。下表也适用于分别导入了本平台两份配置的 Mac 和 Android。

| 在哪里操作 | 两份都用的设置 | 切换时看什么 |
|---|---|---|
| Windows · Clash Verge | 规则模式，TUN、自动路由和严格路由开。Chrome 安全 DNS、显式系统代理/PAC、会替换订阅 DNS 的覆写关。保留已有的 Typeless、向日葵精确直连和 DNS 策略 | 换卡片，在手动组点选对应节点，再进「当前配置」核对增强模式和 `tun.strict-route`。旧卡片可能保存不同的严格路由值。Windows 系统 IPv6 沿用本机已验收的设置 |
| macOS · Clash Verge | 规则模式，TUN、自动路由开，Chrome 走 TUN，系统 HTTP 代理/PAC 关，DNS 随订阅。Mac 的严格路由及网络服务 IPv6 沿用本机已验收值 | 换 Mac 专用卡片，核对末级节点及增强模式。连接页确认新请求经过该节点 |
| Android · Clash Meta | Android VPN 保持接管，**网络 → 系统代理（为 VPN 附加 HTTP 代理）关**，DNS 劫持开。覆写 → DNS → 增强模式选「不修改」。保留“始终开启的 VPN”和“屏蔽未使用 VPN 的所有连接” | 换手机专用配置后按需重连 VPN、核对节点。切回 Game 可以继续关闭附加 HTTP 代理，再用手机浏览器独立复验 |

增强模式由两份文件各自提供。Game 版使用 `fake-ip`，浏览器可从 Clash 收到映射地址，常规 DoH 绑定手动组。代理远端仍可能按域名选择目标地址族。Large 04 版使用 `normal`，应用先取得真实 A 记录。嗅探保留数值目标，Claude 子规则要求收到 IPv4。把域名直接交给显式 HTTP 代理可能触发 `MATCH,REJECT`。切换时无需手动来回改增强模式、TUN 栈或操作系统 IPv6。若合并结果不符，查全局与该卡片的覆写。DNS 跟随版的兜底组若命中，还要核对它指向手动代理组。[转发方式对照](ipv4-egress-case.md#固定节点比较两种转发方式)

**以往实机结果。** 11 月 25 日在 Mac 上比较两版时沿用了同一套系统网络设置。11 月 26 日在 Android 上，Large 04 起初能开普通网站，三个 Claude 主站却只有耗时。用户确认增强模式已是「不修改」、DNS 劫持和两项 VPN 保护已开。新版文件只增补注释。关闭附加 HTTP 系统代理后，三站显示同一 IPv4，Extended 列出东京 Cloudflare。旧 Game 版曾在原设置下使用过，现有手机记录未覆盖关掉附加代理后两版来回切换的同轮对照。12 月 2 日在 Windows 上，用户只开启严格路由后，先前混在 Cloudflare 中的中国移动 DNS 就消失了。这项设置可作为两版共同的起点。[手机实测](ipv4-egress-case.md#手机复测) · [Windows 严格路由实测](windows-runbook.md#3-dns-出现本地运营商时)

**每次实际换卡。** 完成当前设备上受切换影响的任务，记录旧卡片与末级节点。按表选新卡片和节点，用新的无账号连接看三个 Claude 主站是否都实际回显预期 IPv4，再跑 DNSLeakTest Extended，记录解析器运营商和城市。DNS 解析器的地址可以不同于网页出口。Windows 另用终端复核三站及两个公网 IPv6 字面地址。出现本地运营商解析器、三站只有耗时或实际节点不符时，切回此前通过的卡片和节点。首次在某台设备启用 Game 备用版，也要在那台设备验收。[Windows 命令](windows-runbook.md#4-浏览器与终端分别验收) · [Mac 命令](macos-runbook.md#5-不登录账号的网络验收) · [手机验收](android.md#手机验收)

12 月 2 日，用户在 Windows 上用同一套开关验收了两张卡片，最后选回 Large 日本04 主用。Game 版的 Extended 列出日本和美国的 Google，Large 04 版列出两个位于日本的 Cloudflare，两轮均未见中国移动。下次更新沿用这对已验收的 YAML、配套原生基线及选点文件。更早的派生卡片可以从 Verge 移除。[Windows 真机验收](ipv4-egress-case.md#windows-真机验收) · [移除旧卡片](windows-runbook.md#6-回滚与登录顺序)

## 原生代理组或规则大改时

普通更新发现新协议、规则提供方或分流变化会停下来。先从项目根目录对实际私有工作目录运行结构检查。这个命令只读文件，不需要内核。单平台工作目录省略 `--all-platforms`。

```sh
.venv/bin/python scripts/refresh_profiles.py '/实际路径/三端私有目录' --all-platforms --inspect
```

```powershell
$Work = Read-Host '三端私有目录的完整路径'
& .\.venv\Scripts\python.exe scripts/refresh_profiles.py $Work --all-platforms --inspect
```

在本机编辑器比较 `native-before.yaml` 和 `native-after.yaml`，看节点的协议、传输和证书选项，查看原生新增或删除的组、规则与 DNS，再核对旧派生版各组首选及固定成员。结构统计方便定位这些变化。它不读取 GUI 当前选点，也不测试出口。

- **要采用新原生的分组或规则**，在新原生的独立副本中重新应用本设备的 DNS、IPv4 子规则、选点和业务例外。按新组名检查所有规则和 DNS 引用，再运行设备验收。[人工准备指南](manual-setup.md)
- **要继续使用本设备已验收的分流，只换节点**，复制检查输出末行的新版 SHA-256，在前文生成候选的命令末尾追加 `--reviewed-node-pool 摘要`。三端保留 `--all-platforms --core … --geo-dir …`，单端保留 `--platform mac --require-both` 等原参数。原生文件随后有变化时，旧摘要会被拒绝。

后一种方式整条更新内联节点，保留每张旧卡片的组名、规则顺序、DNS 与嗅探。包含整个旧节点池的组随节点增减，固定组保留原名单，嵌套组继续引用本地组。首选或固定成员消失时会停下。原生的远程规则集及其 URL 不会写入候选。本模式支持已审查字段的 SS、SSR、AnyTLS，遇到动态节点 provider、未知节点字段或出站链要再审查。节点的 `skip-cert-verify: true` 会随节点原样保留，表示客户端跳过对代理节点服务器证书的验证。

成功后保留各端完整候选目录和报告。下次继续使用本地分组时，复核新的原生快照并提供本轮摘要。若节点减少到只剩固定组中的几个成员，报告仍记得这个组是固定名单，下次新增的节点不会混入。首次仅有四份 YAML 时，工具从文件首项和当前成员恢复首选与可识别的固定组。

## 自动做什么，何时需要人判断

- 工具按 Mihomo 实际读取的 DNS 出站核对 `nameserver` 和已配置的通用 `fallback`。它们都应通过同一手动组，并沿该组的首选链到达代理节点。节点引导 DNS 单独配置。直连业务沿用设备模板的独立 DNS 策略。原生订阅调整有顺序的 DNS 策略时会提示复核。
- IPv4 版会检查 TLS 嗅探是否覆盖 443 并保留数值目标，以及三个主站是否进入先接收 IPv4、再拒绝其他请求的子规则。本仓库的三个平台都把该子规则放在首位。前置的普通域名业务规则可以保留，只要能排除对三个主站的匹配。前置端口、地址或复杂逻辑规则可能先截获流量，工具会提示复核顺序。实际客户端覆写、DNS 出口和转发结果仍按设备手册验收。
- 选点 JSON 出现重复键、节点凭据被 YAML 读成数字或布尔值、已有节点的出站链或接口设置变化时会停止。遇到凭据类型提示时，先在私有原件中确认字面值及引号，保留前导零等字符。工具的错误消息无需附上凭据。
- 从新版原生读取整条节点记录，包括地址、认证和协议参数。普通全量组随节点上下线更新，保留原优先顺序。固定组只保留自己的名单。全量组的首选下线时，可从新旧两份都存在的同组成员里重新选点，写进 `selections.json` 后重跑。固定组成员下线时，还要复核该设备对应模板中的固定名单。
- 沿用两份派生版各自的 DNS、IPv6、TUN、嗅探、子规则、有序规则及业务例外。上游有新增/删改/重排规则、组成员策略和其他顶层字段变化时会提示复核；不会在不知情时覆盖新规则，也不会把已撤销的直连例外加回来。遇到冲突，用本地编辑器的「选择以进行比较」比较原生前后两份，按业务保留或调整每份定制，再用本机内核与目标端验收，留好新基线。
- 适用范围是这里的**内联节点和显式手动组**。动态 provider、自动组、新协议、独立节点定制与源数据不符等情况交给人工审查。相同名字的节点即使改了密码也可更新，若运营商换了实际出口，运行态仍要复核。
- 工具读取更新前后快照，在临时目录校验所有候选后才一次交付。原生远程订阅仍由 Clash 更新。用户无需付费模型、订阅 URL 或把整份配置粘贴到聊天。回滚时在设备切回旧卡片和节点，再按记录恢复 GUI 与系统开关。
