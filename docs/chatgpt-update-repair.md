# 订阅更新失败时，怎样请网页版 ChatGPT 帮忙

先保留当前可用的 Clash 卡片和上次成功的更新目录。**第一次提问只需要报错和公开代码。** 仓库另备了五份可以直接上传的虚构配置，供 ChatGPT 复现问题。整个排查过程可以用浏览器、文本编辑器和本机终端完成。

## 第一次提问，复制这段话

把方括号换成自己的情况。不知道的项填“未知”。如果终端有好几行红字，优先复制更新器输出的“停止”那一行，以及其中的设备名和文件名。把用户名、绝对路径、私人节点或组名换成占位符。遇到 Python 异常，可附异常类型和脚本行号，先检查报错里有没有引用配置原文。

```text
我用这个公开仓库的 Python 脚本维护 Clash 订阅，现在只有网页版 ChatGPT。请用中文帮我定位问题，让我能按步骤在本机操作。
仓库 https://github.com/YumoeZhung/claude-macos-network-config
我所用的仓库版本或下载日期是 [提交号 / 日期 / 未知]。
我在 [Windows PowerShell / macOS 终端] 上运行，要给 [某一端 / Mac、Windows、Android 三端] 生成配置。
软件版本是 [Python、PyYAML、Mihomo，能找到几个就写几个]。
我执行了 [保留脚本名、--platform、--require-both 或 --all-platforms 等实际参数，把本机路径换成占位符]。
我预期得到 [单端两份 / 三端六份 / 只维护的版本]，实际看到 [脱敏报错或错误输出的具体表现]。
上次成功后，我知道的变化是 [只点了原生订阅更新 / 改过选点 / 换过电脑 / 未知 / 其他]。

请先看这个版本的 scripts/refresh_profiles.py、它导入的 scripts/build_manual_profile.py 和 docs/subscription-update.md。如果打不开仓库，告诉我先贴哪个公开文件。
请指出触发报错的检查，判断是输入或本机环境问题、脚本按设计停止，还是可以复现的代码缺陷。信息不足时，先给我一个本机核对步骤，说明只需回传哪个字段、布尔值或数量。
需要配置时，请从 examples/refresh-repair 的虚构样例开始，告诉我改哪个字段才能重现现象。真实订阅、私有报告和日志只在我的电脑上使用。
如果需要修代码，请给出最小修改、受影响文件的相对路径、能复现原问题的回归测试，以及我这个系统上的验证命令和预期结果。保留原有校验和三端整批失败保护。请标明哪些测试你实际执行了，哪些需要我在本机执行。
```

使用 Git 的人可以在项目目录运行 `git rev-parse --short HEAD` 取得提交号。若本地脚本改过，请注明改过哪个文件。Python 和 PyYAML 版本可用项目虚拟环境的 Python 分别执行 `--version` 和 `-m pip show PyYAML`，后者只需抄 `Version` 一行。Mihomo 版本可在 Clash 的内核信息中查看。

## ChatGPT 需要附件时，发哪些文件

优先给它你实际运行版本的 GitHub 文件链接。若它读不到链接，可在 GitHub 文件页点 **Download raw file** 下载附件，也可以点 **Raw** 后按文件名分段粘贴文本。附件数量有限时先发两个脚本和报错，其余按问题补。需要同时给它几份公开样例时，可以合成一个 `.txt` 上传，每份原文前单独写一行仓库相对路径。

| 遇到的情况 | 可以给网页版的材料 |
|---|---|
| 脚本无法启动，或需要定位报错行 | [更新脚本](../scripts/refresh_profiles.py)、[它依赖的本地模块](../scripts/build_manual_profile.py)、[Python 依赖版本](../scripts/requirements.txt)。缺文件或路径报错时，补充预期文件的名字和“存在 / 缺失”即可 |
| 想复现一次订阅更新 | 从[公开样例目录](../examples/refresh-repair/)取五份文件。[native-before.yaml](../examples/refresh-repair/native-before.yaml) 和 [native-after.yaml](../examples/refresh-repair/native-after.yaml) 是更新前后的虚构原生订阅。[dns-follow.yaml](../examples/refresh-repair/dns-follow.yaml) 和 [ipv4.yaml](../examples/refresh-repair/ipv4.yaml) 是更新**之前**的两份派生模板。[selections.json](../examples/refresh-repair/selections.json) 记录两版各自首选的节点 |
| 涉及三端批量、固定组或上轮报告 | 给[更新器的合成测试](../tests/test_refresh_profiles.py)和[更新手册](subscription-update.md)。测试含三端样例和报告损坏用例。需要 `report.json` 时，用公开样例成功运行后生成的那份。真实报告中的选点、固定组和文件摘要留在本地 |
| 需要修改共用的 YAML 读取逻辑或运行整套测试 | 再给[共用模块的测试](../tests/test_build_manual_profile.py)和测试读取的[公开覆写模板](../templates/profile-overlay.example.yaml) |

**同名文件要看来源。** 可上传的是 GitHub 上 `examples/refresh-repair/` 的文件。Clash 导出的同名 YAML、真实订阅 URL、私有工作目录、完整日志、截图和备份都留在本机。即使遮住 `password`，原件的节点地址、UUID、密钥、请求头或 provider 链接仍可能可用。

如果公开样例没有重现你的故障，让 ChatGPT 问一个具体差异，再在**公开样例的副本**里模拟。例如，“新版字段从字符串变成列表”就用假值写出前后两行，保留字段名、缩进和引号。涉及改名时，用同一个假名对应节点、组成员和选点。无法判断差异时，让它给一条只输出字段名或类型的本地命令。三端模式还可以告诉它哪个平台报错，以及顶层是否有 `native-after.yaml`、该平台子目录里有哪些标准文件名。

## 脚本停止时，怎样判断是否要修代码

| 实际提示或现象 | 先在本机核对 |
|---|---|
| 缺少 `yaml` 模块、找不到内核或 GeoData | 核对实际调用的 Python、`--core` 指向的 Mihomo 可执行文件以及 `--geo-dir` 下报错点名的数据文件。[依赖与路径](subscription-update.md#每次运行) |
| 某份 YAML “未通过本机 Mihomo 校验”或“校验超时” | 记下提示点名的平台和文件，用同一个内核、同一个 GeoData 目录运行下方的成功样例。如果样例通过，把两次结果和内核版本告诉 ChatGPT，让它缩小到出问题的模板或字段 |
| “已选成员下线、改名”或“固定成员已下线” | 在旧模板和新原生里查同一组的成员。全量组可在工作副本的 `selections.json` 重选新旧两边都存在的节点。固定组还需本人确认新名单。[选点和固定组](subscription-update.md#自动做什么何时需要人判断) |
| “旧原生与上轮报告记录的基线不一致” | 从同一平台、同一次成功输出取回 `native-before.yaml` 和配套的 `report.json`。保留原报告的摘要，用它发现拿错文件的问题 |
| 上游改了规则顺序、DNS 策略、组结构或协议 | 在私有目录比较两版原生，确认具体变化及其对当前策略的影响。需要支持新格式时，先用假数据表达这项变化，再请 ChatGPT 提议兼容方案 |
| 合法输入被拒绝，或已产出候选却丢了规则、换了首选 | 让 ChatGPT 在同版本的虚构样例上复现，写出“预期 / 实际”。确认差异后索取补丁。若样例无法重现，让它标出尚缺的证据 |

需要代码修复时，可以接着发这一段。

```text
请用刚才的合成输入展示旧代码怎样复现这个故障，再给我只涉及必要文件的修复和回归测试。我会在项目的新副本里操作。我使用 [Git / 下载 ZIP]。用 Git 时请优先提供可下载的 fix.patch 和该文件的 SHA-256。请用 UTF-8 无 BOM、LF 换行并保留文件末尾换行，确认补丁可用 git apply --check 检查。如果无法提供附件，请给完整的 unified diff 代码块。用 ZIP 时请给我每个改动文件的完整内容和保存路径。
请同时验证正常更新可以生成候选。如果原先首选的节点已从新版订阅的同一代理组中移除，脚本仍应提示人工选点并停止生成。三端模式必须六份全部通过才交付，保留每端的 DNS、IPv4 子规则、业务直连、固定名单和原有选择。真实 Mihomo -t、上轮报告及输入复核都要保留。告诉我测试成功和失败分别会看到什么。
```

## 在本机验证 ChatGPT 给出的修复

1. 在 GitHub 打开故障版本的文件列表，点 **Code → Download ZIP**，解压到**新目录**，保留原工具和上次验收过的配置。如果出错的脚本有本地修改，把故障时的脚本复制到新目录。核对修复只涉及这次故障，特别留意是否增加了上传配置或打印凭据的代码。
   - **使用 Git 时**，将下载的 `fix.patch` 放在新目录根部。在该目录运行 `shasum -a 256 fix.patch`（macOS）或 `Get-FileHash .\fix.patch -Algorithm SHA256`（PowerShell），与聊天里提供的文件摘要核对。执行 `git apply --stat fix.patch` 查看涉及的文件，再执行 `git apply --check fix.patch`。预检通过后执行 `git apply fix.patch`。
   - **只能复制代码块时**，复制完整 diff，用纯文本编辑器保存为 `fix.patch`，并保留最后一行末尾的换行。如果 Git 提示 `corrupt patch at line …`，先核对是否复制完整、文件末尾是否有换行，再重新预检。仍失败就把这行报错发回同一对话，请它重新生成可下载的补丁。
   - **没有 Git 时**，按 ChatGPT 给出的相对路径，在新目录里保存改动文件的完整内容。
2. 在新目录创建项目虚拟环境并安装 `scripts/requirements.txt` 中的依赖。[Windows 与 macOS 安装命令](manual-setup.md#只有原生订阅时首次在本地生成)
3. 先运行全部测试，看到 `OK` 后再用**本机真实 Mihomo** 校验公开样例。命令都从新目录的根目录运行。样例采用 Windows 模板，所以在 Mac 上测试它也填 `--platform windows`。用旧版源码排查时，若缺少 `examples/refresh-repair/`，将本页链接的五个公开文件放到副本的这个目录里。

**Windows PowerShell**

```powershell
& .\.venv\Scripts\python.exe -m unittest discover -s tests -v
if ($LASTEXITCODE -ne 0) { throw '测试未通过，请先查看失败项。' }
$Core = Read-Host 'Mihomo 可执行文件的完整路径'
$Geo = Read-Host '本机 Clash GeoData 目录的完整路径'
& .\.venv\Scripts\python.exe scripts/refresh_profiles.py examples/refresh-repair --platform windows --require-both --core $Core --geo-dir $Geo
```

**macOS 终端**，将最后一行的两个示例路径替换为实际路径。

```sh
.venv/bin/python -m unittest discover -s tests -v &&
  .venv/bin/python scripts/refresh_profiles.py examples/refresh-repair --platform windows --require-both \
    --core '/实际路径/verge-mihomo' --geo-dir '/实际路径/Clash 数据目录'
```

**成功对照。** 原样运行这五个文件，应得到一个新的 `candidates-…` 目录，内含两份 YAML。`report.json` 中 `nodes_added`、`nodes_removed`、`nodes_changed` 都是 `1`。DNS 跟随版首选 `node-game`，IPv4 版首选 `node-main`，它的固定组仍只有 `node-main` 和 `node-game`。

**停止对照。** 把五个公开输入文件单独复制到另一个新目录，编辑这份 `selections.json`，将 `dns-follow` 里 `Manual` 的值从 `node-game` 改成 `node-retired`。用该目录替换命令里的 `examples/refresh-repair` 后重跑。预期提示已选成员下线、退出码为 `1`，该目录内没有新的 `candidates-…`。两个对照之外，还应运行 ChatGPT 为**你这次故障**提供的回归测试。

最后在本机复制一份**真实私有工作目录**，用修复后的工具对这份副本重跑原命令。单端双版本核对两份候选，`--all-platforms` 核对三个平台共六份。逐端核对报告的首选、固定组及两份配置的有序规则与 DNS。仍有失败时继续使用旧卡片，把脱敏错误反馈到同一对话。候选通过本机内核检查后，等使用中的 Claude 会话结束，再按对应设备手册导入新卡片，验收实际出口和 DNS。公开样例仅用于本地静态验证。[真实订阅更新与设备验收](subscription-update.md)
