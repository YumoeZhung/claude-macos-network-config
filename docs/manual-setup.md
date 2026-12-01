# 登录前人工准备

已有本设备的完整配置时，直接从下表选设备，无需安装 Python 或使用 AI。免费网页 AI 可以解释脱敏字段。带节点密码的完整 YAML、订阅链接和原始日志保存在本人设备上。

| 手里的材料 | 从哪里开始 | 完成标志 |
|---|---|---|
| Windows 已有完整 YAML | [Windows 手册](windows-runbook.md)第 1–4 步 | 规则/TUN 生效，浏览器、终端、DNS、IPv6 和必要直连分别有结果 |
| Mac 已有完整 YAML | 下方 Mac 快速清单及 [macOS 手册](macos-runbook.md)第 0–5 节 | 目标 HTTPS 和 DNS 上游走选定节点，现有上网服务的 IPv6 状态已核对 |
| 手机已有专用 YAML | [Android 设置表](android.md#clash-meta) | 手机在实际使用的 Wi-Fi 或移动网络上独立通过检查 |
| 手里只有原生订阅 | 先执行下方首次生成，再选本设备的手册 | 得到可回滚、已用本机内核校验的本地候选 |
| 供应商更新，已经有定制版 | [定期离线更新](subscription-update.md) | 生成新候选，逐台验收后保留旧版回退 |

## Mac 快速清单

1. 完成正在进行的 Claude 任务，分别退出 Desktop、Code、网页、扩展和自动任务。若曾在浏览器使用旧账号，按明确范围清理该站点数据。将原订阅、末级节点、系统代理、TUN、Chrome 安全 DNS 和各上网服务的 IPv6 原值保存在本地。
2. Clash Verge → 订阅 → 新建本地配置，导入 Mac 专用 YAML。选「规则」、手动末级节点和 TUN。真实 IPv4 版的 Chrome 使用 TUN 接管，检查系统/PAC/浏览器代理；核对仍需要显式代理的其他应用。本方案让 Chrome 关闭“使用安全 DNS”，由 Clash 解析；代理扩展可以停用。用设置搜索框可直接搜索“安全 DNS”。
3. 设置 → Clash 设置 → IPv6 关闭；使用文件自带的 DNS 时，关闭会替换它的 GUI DNS 覆写。在「当前配置」核对 `ipv6`、`dns.ipv6`、增强模式和 `nameserver` 末尾的实际选择组。使用 TUN 小齿轮核对自动路由和 DNS 劫持。Mac 的严格路由取值沿用已验收状态；Windows 有独立的多网卡 DNS 检查。
4. 系统设置 → 网络 → 实际上网服务 → 详细信息 → TCP/IP。GUI 没有关闭 IPv6 的选项时可在终端用 `networksetup -listallnetworkservices` 列出服务，用 `networksetup -getinfo '实际服务名'` 记下原值，再按 macOS 手册仅对适用服务设置。手册同时给出 Off、Automatic、Manual 等状态的恢复原则。[Mac 设置与回滚](macos-runbook.md#4-双层关闭-ipv6)
5. 在 Chrome 检查 IPinfo 网页出口、CleanIP 三个站点和浏览器 IPv4、DNSLeakTest Extended 完整运营商列表，单看 WebRTC 候选。终端跑 IPv4 成功 + 两个指定公网 IPv6 连接探针，以及三个域名各自的 trace。把实际出口、入口机房与 Clash 连接链对应。业务直连请打开真实业务，由连接界面核对命中。具体命令与判读见 [Mac 无账号验收](macos-runbook.md#5-不登录账号的网络验收)。

## 只有原生订阅时，首次在本地生成

在 Clash 订阅卡片找到自己的**原生配置文件**，复制为私有目录中的 `native-before.yaml`。设置页的「当前配置」含 GUI 合并结果和控制器信息，订阅列表 `profiles.yaml` 只保存索引；两者都不作为原生输入。选一个已存在的手动 `select` 组，记下它的准确名称、末级节点以及你确实需要直连的应用/域名。仓库不含任何供应商节点。

下面从下载或克隆的项目根目录运行。一次性安装 Python 3.9+ 与 PyYAML。Windows 使用 PowerShell；如果安装的 Python 只有 `python` 命令，将首行的 `py -3` 换成 `python`。

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r scripts/requirements.txt
$Py = (Resolve-Path '.\.venv\Scripts\python.exe').Path
$Work = Read-Host '私有工作目录的完整路径'
$Group = Read-Host '原生订阅中的手动选择组全名'
Copy-Item templates/profile-overlay.example.yaml "$Work/overlay.yaml"
& $Py scripts/build_manual_profile.py --source "$Work/native-before.yaml" --overlay "$Work/overlay.yaml" --selector $Group --platform windows --variant dns-follow --output "$Work/dns-follow.yaml"
& $Py scripts/build_manual_profile.py --source "$Work/native-before.yaml" --overlay "$Work/overlay.yaml" --selector $Group --platform windows --variant ipv4 --output "$Work/ipv4.yaml"
```

Mac 在终端使用下面的命令。先把路径与组名改为自己的值；路径中有空格时保留引号。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r scripts/requirements.txt
WORK="$HOME/ClaudeNetwork"
GROUP='填入实际手动组全名'
mkdir -p "$WORK"
cp -n templates/profile-overlay.example.yaml "$WORK/overlay.yaml"
.venv/bin/python scripts/build_manual_profile.py --source "$WORK/native-before.yaml" --overlay "$WORK/overlay.yaml" --selector "$GROUP" --platform mac --variant dns-follow --output "$WORK/dns-follow.yaml"
.venv/bin/python scripts/build_manual_profile.py --source "$WORK/native-before.yaml" --overlay "$WORK/overlay.yaml" --selector "$GROUP" --platform mac --variant ipv4 --output "$WORK/ipv4.yaml"
```

- **两种策略。** DNS 跟随版使用 fake-ip 和绑定手动组的普通加密 DNS；真实 IPv4 版使用 `normal`、保留目标 IPv4 的嗅探、限定目标域名的 IPv4 子规则。若现有 DNS 跟随版已满足需要，可继续用它。生成器保留原生节点、现有组和原规则次序；它不会替人挑选节点或自动删除原生直连例外。
- **第一次合并。** 可以先私下编辑 `overlay.yaml`，按需要添加精确业务规则。检查原生遗留的 fallback、DNS policy、fake-ip 过滤和路由排除是否符合用途。存在同一项时按结构合并；生成器会拒绝覆盖已有候选，重新生成请给新文件名。供应商若原有 provider 或相对路径资源，需随校验目录准备相应依赖。
- **手机。** 在独立私有目录放手机自己的原生来源，从上面同一程序执行 `--platform android`。它去除桌面 TUN 块，保留 VPN 接管所需设置；在合并前审查源文件中已有的电脑进程规则和业务 DNS 例外。将手机候选私下传到设备，用手机手册检查附加 HTTP 代理、DNS 劫持、客户端覆写和系统 VPN。
- **校验后使用。** 在 Verge 设置中找到本机实际内核和 GeoData，按相应电脑手册用 `mihomo -t -d … -f …` 检查。然后新建本地配置，手动选定末级节点。DNS/HTTPS/IPv6 和业务验收都使用加载后的实际路径。若失败，恢复原订阅、原节点及改过的系统/GUI 开关。已有正确候选时直接走导入与验收流程即可。

首次使用 Claude 时，电脑无账号验收 → 手机环境与独立验收 → 手机官方 App、用户登录和订阅 → 电脑复核并登录。已经有同账号手机订阅的人，核对现有权益即可。详情见 [Android 手册](android.md)和[总流程](../README.md)。
