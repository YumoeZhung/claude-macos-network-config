# 本机 Agent 首次配置手册

**给使用者：** 把 [README 的首次配置指令](../README.md#第一次配置或新增设备)发给能操作这台设备的 Agent。它完成本机检查后，你按[浏览器验收表](../README.md#网络检测入口)看结果。已有定制配置、这次要同步供应商的新节点时，使用[更新指令](../README.md#更新已有订阅)。

## Agent 从哪里开始

1. 先读 [AGENTS.md](../AGENTS.md)。只读确认目标设备、正在使用的 Claude 会话、当前卡片与末级节点。Claude 仍在工作时保留现场。准备实际改网时，确认相关会话已退出，包括浏览器扩展。按授权备份客户端及系统原值，确认预期出口地区和需要直连的业务。
2. **已有本设备的完整配置**，直接走下表的设备手册。**只有原生订阅**，Agent 从本机卡片或私有文件找到源 YAML，再按[首次生成](#只有原生订阅时首次在本地生成)建立独立配置。只有订阅链接时，在目标客户端本机私密导入，原始链接、节点字段及整份配置不输出到对话。多份订阅且无法判断来源时，请用户指出卡片名称。
3. Agent 用实际内核做文件校验，作为新卡导入并核对实际选点、GUI 覆写和连接。准备好后把设备、网络、卡片、末级节点及验收链接发给用户。把用户看到的页面结果与本机证据合在同一份[验收报告](../templates/acceptance-report.md)中。

| 设备 | 配置与无账号检查 |
|---|---|
| Windows | [Windows 手册](windows-runbook.md)第 1–4 步。核实 TUN、严格路由、DNS、IPv6 和经授权的业务直连。 |
| macOS | [macOS 手册](macos-runbook.md)第 0–5 节及下方快速清单。核实目标 HTTPS 和 DNS 上游的实际代理链。 |
| Android | [手机手册](android.md#设置顺序)。使用手机专用文件，在实际使用的 Wi-Fi 或移动网络上验收。电脑 Agent 只有文件生成权限时，交给能操作手机的 Agent 继续，报告写明「手机待导入／待验收」。 |

## 每台设备选哪一种配置

两版都把常规加密 DNS 发往手动选择的代理组。用于解析代理节点自身的引导 DNS、本机明确保留的直连业务 DNS 另计。区别在于发起 HTTPS 连接时，代理拿到的是域名还是真实目标 IPv4。

| 设备用途 | Agent 采用的配置 |
|---|---|
| 新用户希望三个 Claude 主站走 IPv4，电脑使用 TUN 或手机使用 VPN，由 Clash 解析域名 | 优先只生成 `ipv4.yaml`。客户端取得真实 A 记录，嗅探主机名用于分流并保留数值目的地址。Claude 子规则只放行已有目标 IPv4 的连接。三个站本轮是否回显同一公网 IPv4，仍要实测。 |
| 既有 fake-ip 已验收，或应用必须把域名交给显式代理，而使用者接受远端选择地址族 | 使用 `dns-follow.yaml`。客户端可取得映射地址，内核还原域名后可交给代理节点，远端可能走 IPv4 或 IPv6。仅含域名的请求在 IPv4 版的 Claude 子规则中可能被拒绝。 |

同一张 IPv4 卡可以在手动组内切换多个节点。海豚湾三节点和四节点的同轮候选之间，仅有一项变化：手动组末尾加入已在节点池中的 Game 日本。普通用户从自己的订阅选用本人的节点。需要两种转发方式作对照或备用时才生成两张；提出严格 IPv4 要求时，先解决接管问题再验收。[同节点的转发实测](ipv4-egress-case.md#固定节点比较两种转发方式)

## Mac 快速清单

1. 完成正在进行的 Claude 任务，分别退出 Desktop、Code、网页、扩展和自动任务。若曾在浏览器使用旧账号，按明确范围清理该站点数据。将原订阅、末级节点、系统代理、TUN、Chrome 安全 DNS 和各上网服务的 IPv6 原值保存在本地。
2. Clash Verge → 订阅 → 新建本地配置，导入 Mac 专用 YAML。选「规则」、手动末级节点和 TUN。真实 IPv4 版的 Chrome 使用 TUN 接管，检查系统/PAC/浏览器代理；核对仍需要显式代理的其他应用。本方案让 Chrome 关闭“使用安全 DNS”，由 Clash 解析；代理扩展可以停用。用设置搜索框可直接搜索“安全 DNS”。
3. 设置 → Clash 设置 → IPv6 关闭；使用文件自带的 DNS 时，关闭会替换它的 GUI DNS 覆写。在「当前配置」核对 `ipv6`、`dns.ipv6`、增强模式和 `nameserver` 末尾的实际选择组。使用 TUN 小齿轮核对自动路由和 DNS 劫持。Mac 的严格路由取值沿用已验收状态；Windows 有独立的多网卡 DNS 检查。
4. 系统设置 → 网络 → 实际上网服务 → 详细信息 → TCP/IP。GUI 没有关闭 IPv6 的选项时可在终端用 `networksetup -listallnetworkservices` 列出服务，用 `networksetup -getinfo '实际服务名'` 记下原值，再按 macOS 手册仅对适用服务设置。手册同时给出 Off、Automatic、Manual 等状态的恢复原则。[Mac 设置与回滚](macos-runbook.md#4-双层关闭-ipv6)
5. Agent 跑 IPv4 成功对照、两个公网 IPv6 字面地址探针和三个域名各自的 trace，核对实际代理链和业务直连。然后请用户在这台 Mac 的浏览器验收三站出口、DNS 和 WebRTC。[Mac 无账号验收](macos-runbook.md#5-不登录账号的网络验收) · [给用户的验收表](../README.md#网络检测入口)

## 只有原生订阅时，首次在本地生成

Agent 在 Clash 订阅卡片定位**原生配置文件**，复制为新的私有工作目录中的 `native-before.yaml`。「当前配置」含 GUI 合并结果和控制器信息，`profiles.yaml` 只保存索引。读取源文件中的手动 `select` 组，明确它的实际名称、目标末级节点和需要直连的应用／域名。仓库中的覆写模板只是片段，须配合本人的完整订阅。

下面的命令由 Agent 在项目根目录执行。复用具备仓库依赖的 Python 3.9+ 环境，首次安装依赖才运行环境创建和 pip 命令。将 `templates/profile-overlay.example.yaml` 复制到私有工作目录并命名为 `overlay.yaml`，先合入已确认的业务规则，再生成所需版本。Windows 使用 PowerShell，`$Work` 和 `$Group` 分别取该目录与实际组名，有些安装的 Python 启动命令为 `python`。

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r scripts/requirements.txt
$Py = (Resolve-Path '.\.venv\Scripts\python.exe').Path
& $Py scripts/build_manual_profile.py --source "$Work/native-before.yaml" --overlay "$Work/overlay.yaml" --selector $Group --platform windows --variant ipv4 --output "$Work/ipv4.yaml"
```

macOS 使用下列命令。`WORK` 和 `GROUP` 取本机定位到的私有目录和组名。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r scripts/requirements.txt
.venv/bin/python scripts/build_manual_profile.py --source "$WORK/native-before.yaml" --overlay "$WORK/overlay.yaml" --selector "$GROUP" --platform mac --variant ipv4 --output "$WORK/ipv4.yaml"
```

- **按目标生成。** 上例只生成 IPv4 卡。需要 DNS 跟随版时，用 `--variant dns-follow` 和输出名 `dns-follow.yaml`。需要两种时分别执行。生成器保留原生节点、现有组和原规则次序。Agent 按用户目标确认首选和固定候选，核对最终节点及原生直连例外。
- **第一次合并。** 可以先私下编辑 `overlay.yaml`，按需要添加精确业务规则。检查原生遗留的 fallback、DNS policy、fake-ip 过滤和路由排除是否符合用途。存在同一项时按结构合并；生成器会拒绝覆盖已有候选，重新生成请给新文件名。供应商若原有 provider 或相对路径资源，需随校验目录准备相应依赖。
- **手机。** 在独立私有目录放手机自己的原生来源，从上面同一程序执行 `--platform android`。它去除桌面 TUN 块，保留 VPN 接管所需设置；在合并前审查源文件中已有的电脑进程规则和业务 DNS 例外。将手机候选私下传到设备，用手机手册检查附加 HTTP 代理、DNS 劫持、客户端覆写和系统 VPN。
- **留给下次更新。** 候选用安装版本的 `mihomo -t -d … -f …` 和独立数据目录校验。导入后核对 GUI 选定的末级节点。按设备保留本轮原生快照、实际验收的派生文件和选点；Agent 在后续[订阅更新](subscription-update.md)时直接读取。失败时按备份恢复，并将问题留在本设备排查。

首次使用 Claude 时，电脑无账号验收 → 手机环境与独立验收 → 手机官方 App、用户登录和订阅 → 电脑复核并登录。已经有同账号手机订阅的人，核对现有权益即可。详情见 [Android 手册](android.md)和[总流程](../README.md)。
