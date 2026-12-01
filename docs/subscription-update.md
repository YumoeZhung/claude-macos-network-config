# 不使用 AI 的定期订阅更新

选择本地代码转换。相同输入可以重算、逐字段核对，并用自己的内核验证。供应商能改节点、规则、协议乃至实际出口，文件通过检查仍需设备实测。免费网页 AI 适合解释脱敏报错或示例差异。把三个真实 YAML 交给云端会同时暴露可用的节点凭据，也难以发现少一条规则、换了顺序或换了默认节点。

## 第一次留好基线

从同一设备和供应商取三份**订阅卡片源文件**，在用户自己的本地目录放下表中的文件。Windows 可选用户目录下不经云盘同步的文件夹，Mac 亦然。Mac、Windows、Android 分目录。普通远程订阅的「更新」只更新原生，两个本地派生版各自独立。

| 私有文件 | 从哪里取得 |
|---|---|
| `native-before.yaml` | 点击更新**之前**，复制原生订阅卡片引用的 YAML。若有自动更新，先保存与定制版对应的快照 |
| `dns-follow.yaml` | 当前已验收的 DNS 跟随本地订阅原件（fake-ip） |
| `ipv4.yaml` | 当前已验收的真实 IPv4 本地订阅原件（normal、sniffer 和子规则） |
| `native-after.yaml` | 在 Clash 点原生卡片的更新，成功后复制那张卡片的新文件到这里 |
| `selections.json`（可选） | GUI 保存的实际选点可能优先于 YAML 首项。两者不同时按下面示例记录 |

正在使用的客户端和远程任务应先结束，再在对应设备更新或切换。已有成对候选时，验收后把同一输出目录的 `native-before.yaml`、`dns-follow.yaml`、`ipv4.yaml` 和已有的 `selections.json` 一起留下。下次只需补上新原生订阅卡片的 `native-after.yaml`。已经更新而基线遗失时，先找私有备份。缺少可信基线时，重新建副本，逐项恢复并复核已有规则、组及选点，再留好基线。[首次生成](manual-setup.md)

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
& .\.venv\Scripts\python.exe scripts/refresh_profiles.py $Work --core $Core --geo-dir $Geo --require-both
if ($LASTEXITCODE -ne 0) { throw '本次没有生成候选，请查看上方原因。' }
```

macOS 终端（将三个路径替换为实际位置）：

```sh
.venv/bin/python scripts/refresh_profiles.py "$HOME/ClaudeNetwork" --core '/实际路径/verge-mihomo' --geo-dir '/实际路径/Clash 数据目录' --require-both
```

两份都要维护就保留 `--require-both`。缺少任何一份、首选节点下线或任一内核校验失败，整批停止，旧卡片仍可用。有意只维护一种的设备可以省略此参数，只放那一种模板。

成功时打印一个新 `candidates-…` 目录。在 `report.json` 的 `profiles` 下确认有 `dns-follow` 和 `ipv4` 两项，看各自的 `selections`、规则数、文件 SHA256 以及本轮节点变动数。把两份 YAML 各自导入为**新的本地配置**，保留旧卡片。若后来改过派生规则或 GUI 选点，先同步回私有工作副本，再做下次更新。

## 一次生成三端配置

如果三端使用同一份原生订阅，可以在一台电脑上运行下面任意一段命令。它依次调用更新器三次，共生成六份 YAML。每个平台都有自己的 `dns-follow.yaml`（本例首选 Game 日本）和 `ipv4.yaml`（本例首选 Large 日本04）。Windows 文件保留严格路由，Mac 文件保留 Mac 的业务规则，手机文件由 Android VPN 接管。

每轮准备一个私有目录，里面的 `mac`、`windows`、`android` 三个子目录各放该平台上轮的 `native-before.yaml`、两份派生 YAML 和已有的 `selections.json`。将本次更新的原生文件保存为这个私有目录顶层的 `native-after.yaml`。从项目根目录执行。

**用 Mac 生成六份。** 将三个路径换成本机的实际位置。

```sh
(
  set -eu
  WORK='/实际路径/三端私有目录'
  CORE='/实际路径/verge-mihomo'
  GEO='/实际路径/Clash 数据目录'
  for platform in mac windows android; do
    folder="$WORK/$platform"
    cp "$WORK/native-after.yaml" "$folder/native-after.yaml"
    .venv/bin/python scripts/refresh_profiles.py "$folder" --core "$CORE" --geo-dir "$GEO" --require-both
  done
)
```

**用 Windows 生成六份。** 在 PowerShell 中执行。

```powershell
$Work = Read-Host '三端私有目录的完整路径'
$Core = Read-Host 'Mihomo 可执行文件的完整路径'
$Geo = Read-Host '保存 GeoData 的目录'
foreach ($platform in 'mac','windows','android') {
    $folder = Join-Path $Work $platform
    Copy-Item -LiteralPath "$Work/native-after.yaml" -Destination "$folder/native-after.yaml" -ErrorAction Stop
    & .\.venv\Scripts\python.exe scripts/refresh_profiles.py $folder --core $Core --geo-dir $Geo --require-both
    if ($LASTEXITCODE -ne 0) { throw "$platform 更新停止，请查看上方原因。" }
}
```

成功时依次打印三个 `candidates-…` 目录。即使文件同名，也要从各自平台的目录取用。每次调用分别校验一对文件，某个平台失败时，已完成平台的候选仍保存在磁盘。三次都成功后再分发，各设备验收后，把对应输出目录的内容放进下一轮的同名平台子目录。在电脑上完成的 Mihomo 静态校验与手机实际 VPN、Windows 实际 TUN 的验收分别记录。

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

## 自动做什么，何时需要人判断

- 从新版原生读取整条节点记录，包括地址、认证和协议参数；普通全量组随节点上下线更新，保留原优先顺序。精简过的固定成员组保留自己的名单。手选节点消失、固定成员消失时停止，由使用者重新选定。
- 沿用两份派生版各自的 DNS、IPv6、TUN、嗅探、子规则、有序规则及业务例外。上游有新增/删改/重排规则、组成员策略和其他顶层字段变化时会提示复核；不会在不知情时覆盖新规则，也不会把已撤销的直连例外加回来。遇到冲突，用本地编辑器的「选择以进行比较」比较原生前后两份，按业务保留或调整每份定制，再用本机内核与目标端验收，留好新基线。
- 适用范围是这里的**内联节点和显式手动组**。动态 provider、自动组、新协议、独立节点定制与源数据不符等情况交给人工审查。相同名字的节点即使改了密码也可更新，若运营商换了实际出口，运行态仍要复核。
- 工具读取更新前后快照，在临时目录校验所有候选后才一次交付。原生远程订阅仍由 Clash 更新。用户无需付费模型、订阅 URL 或把整份配置粘贴到聊天。回滚时在设备切回旧卡片和节点，再按记录恢复 GUI 与系统开关。
