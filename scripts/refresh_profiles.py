#!/usr/bin/env python3
"""Refresh local DNS-follow and IPv4 profiles using before/after native YAMLs."""
import argparse
from collections import Counter
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from urllib.parse import unquote

import yaml

from build_manual_profile import ProfileError, parse_yaml, string_list

VARIANTS = {"dns-follow": "fake-ip", "ipv4": "normal"}
PLATFORMS = ("mac", "windows", "android")
BUILTINS = {"DIRECT", "REJECT", "REJECT-DROP", "PASS", "COMPATIBLE", "GLOBAL"}
NODE_ROUTING = {"dialer-proxy", "interface-name", "routing-mark", "ip-version"}


def signature(value):
    # Python considers True and 1 equal, even inside nested mappings.
    try:
        return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False)
    except (ValueError, TypeError):
        raise ProfileError("配置含无法可靠比较的 YAML 值。请检查日期、非有限数值或特殊标签。") from None


def without(mapping, keys):
    return {k: v for k, v in mapping.items() if k not in keys}


def dns_policy_order(profile):
    # Mihomo reads these two DNS mappings in declaration order.
    dns = profile.get("dns")
    if not isinstance(dns, dict):
        return ()
    return tuple(tuple(dns[key]) for key in ("nameserver-policy", "proxy-server-nameserver-policy")
                 if isinstance(dns.get(key), dict))


def named(entries):
    if not isinstance(entries, list) or not entries:
        raise ProfileError("需要有名称的内联节点和手动组。")
    result = {}
    for entry in entries:
        if not isinstance(entry, dict):
            raise ProfileError("节点或组格式错误。")
        name = entry.get("name")
        if not isinstance(name, str) or not name or name in result or name in BUILTINS:
            raise ProfileError("节点或组的名称为空、重复或与内置策略冲突。")
        result[name] = entry
    return result


def inventory(profile):
    if profile.get("proxy-providers") or profile.get("rule-providers"):
        raise ProfileError("此更新器处理内联节点和规则；provider 需单独审查。")
    nodes = named(profile.get("proxies"))
    groups = named(profile.get("proxy-groups"))
    if any(not isinstance(p.get("type"), str) or not p["type"] for p in nodes.values()):
        raise ProfileError("节点缺少有效的协议名称。")
    if nodes.keys() & groups.keys():
        raise ProfileError("节点与组重名。")
    possible = nodes.keys() | groups.keys() | BUILTINS
    for group in groups.values():
        members = group.get("proxies")
        dynamic = any(group.get(k) for k in ("use", "include-all", "include-all-proxies", "include-all-providers"))
        if (group.get("type") != "select" or dynamic or not isinstance(members, list)
                or not members or any(not isinstance(m, str) or m not in possible for m in members)
                or len(members) != len(set(members))):
            raise ProfileError("需要成员明确的手动组；请检查空组、重复、失效引用或自动组选项。")
    return nodes, groups


def check_upstream(before, after):
    old_nodes, old_groups = inventory(before)
    new_nodes, new_groups = inventory(after)
    changed = {k for k in before.keys() | after.keys()
               if k not in {"proxies", "proxy-groups"} and
               (k not in before or k not in after or signature(before[k]) != signature(after[k]))}
    if changed or dns_policy_order(before) != dns_policy_order(after):
        area = "分流规则" if "rules" in changed else "DNS 策略顺序或其他顶层设置"
        raise ProfileError(f"原生订阅的{area}有变化，请用本地比较工具复核两个版本。")
    def routing(node):
        return signature({k: node[k] for k in NODE_ROUTING if k in node})

    known = {p["type"] for p in old_nodes.values()}
    known_routes = {(p["type"], routing(p)) for p in old_nodes.values()}
    for name, node in new_nodes.items():
        if (node["type"] not in known or node["type"].lower() in {"direct", "reject", "pass", "dns", "compatible"}
                or (name in old_nodes and node["type"] != old_nodes[name]["type"])):
            raise ProfileError("节点协议或出站类型有变，需复核。")
        route = routing(node)
        if ((name in old_nodes and route != routing(old_nodes[name]))
                or (node["type"], route) not in known_routes):
            raise ProfileError("节点的出站链、接口、路由标记或 IP 版本选项有变化，需复核。")
    if old_groups.keys() != new_groups.keys():
        raise ProfileError("原生代理组新增、删除或改名，需复核。")
    stable = (old_nodes.keys() & new_nodes.keys()) | old_groups.keys() | BUILTINS
    for name, old in old_groups.items():
        new = new_groups[name]
        if (signature(without(old, {"proxies"})) != signature(without(new, {"proxies"}))
                or [m for m in old["proxies"] if m in stable] != [m for m in new["proxies"] if m in stable]):
            raise ProfileError("原生组策略、已有成员归属或相对顺序有变化，需复核。")
    return old_nodes, old_groups, new_nodes, new_groups


def check_template_nodes(nodes, old_nodes):
    # A previously exported pool can have older display names (including quota labels).
    # Compare full records for shared names and multisets of unnamed records for the rest.
    def payloads(pool, keys):
        return Counter(signature(without(pool[k], {"name"})) for k in keys)
    if (any(signature(nodes[k]) != signature(old_nodes[k]) for k in nodes.keys() & old_nodes.keys())
            or payloads(nodes, nodes.keys() - old_nodes.keys()) != payloads(old_nodes, old_nodes.keys() - nodes.keys())):
        raise ProfileError("派生节点数据与旧原生基线不对应。请核对源文件或审查节点定制。")


def dns_outbound(server):
    # Mihomo decodes the whole URL fragment, then uses the last bare token as
    # the outbound. Tokens containing '=' are DNS options, not a proxy name.
    fragment = unquote(server.partition("#")[2])
    return next((part for part in reversed(fragment.split("&")) if "=" not in part), "")


def dns_selector(template, variant, groups):
    dns = template.get("dns", {})
    if (not isinstance(dns, dict) or dns.get("enable") is not True or dns.get("ipv6") is not False
            or dns.get("enhanced-mode") != VARIANTS[variant]):
        raise ProfileError("请核对 DNS 已启用、DNS IPv6 已关闭、增强模式与派生版本一致。")
    servers = dns.get("nameserver")
    fallback = dns.get("fallback", [])
    bootstrap = dns.get("proxy-server-nameserver")
    if (not string_list(servers) or not servers or not string_list(fallback)
            or not string_list(bootstrap) or not bootstrap or not all(bootstrap)):
        raise ProfileError("需要常规加密 DNS 以及独立的节点引导 DNS。")
    selected = set()
    for server in servers + fallback:
        outbound = dns_outbound(server)
        if not server.startswith(("https://", "tls://", "quic://", "h3://")) or outbound not in groups:
            raise ProfileError("常规加密 DNS 与 fallback 必须绑定实际存在的手动选择组。")
        selected.add(outbound)
    if len(selected) != 1:
        raise ProfileError("常规 DNS 的上游选择组不一致。")
    selector = selected.pop()
    if any(dns_outbound(server) == selector for server in bootstrap):
        raise ProfileError("引导 DNS 依赖常规 DNS 的同一选择组，请核对节点名的独立解析路径。")
    return selector


def matches_host(host, kind, value):
    value = value.lower().rstrip(".")
    if kind == "DOMAIN-SUFFIX":
        return host == value or host.endswith("." + value)
    if kind == "DOMAIN-KEYWORD":
        return value in host
    return kind == "DOMAIN" and host == value


def sniffs_https(ports):
    if not isinstance(ports, list):
        return False
    # In Mihomo an empty port list matches every port.
    ranges = [str(port).strip() for port in ports if port != ""]
    for value in ranges:
        bounds = re.fullmatch(r"\[?\s*(\d+)\s*(?:-\s*(\d+)\s*)?\]?", value)
        if bounds and int(bounds[1]) <= 443 <= int(bounds[2] or bounds[1]):
            return True
    return not ranges


def check_ipv4_path(template, selector):
    sniffer = template.get("sniffer")
    if (not isinstance(sniffer, dict) or sniffer.get("enable") is not True
            or sniffer.get("parse-pure-ip") is not True or sniffer.get("override-destination") is not False):
        raise ProfileError("IPv4 模板需要启用嗅探和 parse-pure-ip，并保留数值目的地址。")
    protocols = sniffer.get("sniff", {})
    if not isinstance(protocols, dict) or any(not isinstance(opts, dict)
            or opts.get("override-destination", False) is not False for opts in protocols.values()):
        raise ProfileError("IPv4 模板的协议嗅探覆写会改变数值目的地址。")
    if protocols:
        tls = [opts for name, opts in protocols.items() if name.upper() == "TLS"]
        if len(tls) != 1 or not sniffs_https(tls[0].get("ports", [])):
            raise ProfileError("IPv4 模板的 TLS 嗅探需要覆盖 HTTPS 端口 443。")
    else:
        legacy = sniffer.get("sniffing", [])
        if (not string_list(legacy) or "TLS" not in {s.upper() for s in legacy}
                or not sniffs_https(sniffer.get("port-whitelist", []))):
            raise ProfileError("IPv4 模板缺少覆盖 HTTPS 端口 443 的 TLS 嗅探设置。")
    expected = [f"IP-CIDR,0.0.0.0/0,{selector},no-resolve", "MATCH,REJECT"]
    nested = template.get("sub-rules")
    if not isinstance(nested, dict):
        raise ProfileError("IPv4 模板缺少目标子规则。")
    remaining = {"claude.ai", "api.anthropic.com", "platform.claude.com"}
    for rule in template["rules"]:
        kind, _, rest = rule.partition(",")
        kind = kind.strip().upper()
        if not remaining or kind == "MATCH":
            break
        if kind != "SUB-RULE":
            if kind not in {"DOMAIN", "DOMAIN-SUFFIX", "DOMAIN-KEYWORD"}:
                raise ProfileError("IPv4 主站子规则之前有无法排除优先匹配的规则，请复核顺序。")
            value = rest.partition(",")[0].strip()
            if any(matches_host(h, kind, value) for h in remaining):
                raise ProfileError("IPv4 主站会先命中普通域名规则，请核对子规则的顺序。")
            continue
        condition, _, target = rest.rpartition(",")
        condition = re.sub(r"\s*([(),])\s*", r"\1", condition.strip()).upper()
        compound = condition.startswith("(OR,(") and condition.endswith("))")
        if compound:
            condition = condition[5:-2]
        atoms = re.findall(r"\((DOMAIN(?:-SUFFIX)?),([^,()]+)\)", condition)
        if (not atoms or (not compound and len(atoms) != 1)
                or ",".join(f"({kind},{domain})" for kind, domain in atoms) != condition):
            raise ProfileError("IPv4 主站之前有无法判断匹配范围的子规则，请复核条件和顺序。")
        matched = {h for h in remaining if any(matches_host(h, op, domain) for op, domain in atoms)}
        if matched and nested.get(target.strip()) != expected:
            raise ProfileError("IPv4 主站引用的子规则必须先转发已有 IPv4，再拒绝其余请求。")
        remaining -= matched
    if remaining:
        raise ProfileError("IPv4 模板的三个主站需要在兜底之前进入保留数值 IPv4 的子规则。")


def tracks_upstream(members, original, nodes, old_nodes):
    current, previous = set(members), set(original)
    return (current == previous or
            (nodes.keys() <= current and old_nodes.keys() <= previous
             and current - nodes.keys() == previous - old_nodes.keys()))


def refresh(template, variant, choices, state, after):
    profile, _ = refresh_with_policy(template, variant, choices, state, after, ())
    return profile


def refresh_with_policy(template, variant, choices, state, after, previous_fixed):
    old_nodes, old_groups, new_nodes, new_groups = state
    nodes, groups = inventory(template)
    check_template_nodes(nodes, old_nodes)
    if template.get("mode") != "rule" or template.get("ipv6") is not False:
        raise ProfileError("模板的规则模式或 IPv6 与此流程不一致。")
    if not string_list(template.get("rules")) or not template["rules"]:
        raise ProfileError("派生模板缺少有序分流规则。")
    selector = dns_selector(template, variant, groups)
    if variant == "ipv4":
        check_ipv4_path(template, selector)
    if not isinstance(choices, dict) or not choices.keys() <= groups.keys() or groups.keys() != old_groups.keys():
        raise ProfileError("模板或选点文件的组名与原生基线不匹配。")
    if any(k == "secret" or k.startswith(("external-controller", "external-ui")) for k in template):
        raise ProfileError("请使用本地订阅原件作为模板；其中存在 GUI 控制字段。")

    built_groups = []
    fixed_groups = set(previous_fixed)
    if not fixed_groups <= groups.keys():
        raise ProfileError("上轮报告中的固定组与本轮模板不匹配。")
    for name, group in groups.items():
        members = group["proxies"]
        original = old_groups[name]["proxies"]
        updated = new_groups[name]["proxies"]
        updated_names = set(updated)
        selected = choices.get(name, members[0])
        if not isinstance(selected, str) or selected not in members or selected not in updated_names:
            raise ProfileError(f"组「{name}」的已选成员下线、改名或不在该组；请人工选点。")
        if name not in fixed_groups and tracks_upstream(members, original, nodes, old_nodes):
            retained = [m for m in members if m in updated_names]
            kept = set(retained)
            pool = retained + [m for m in updated if m not in kept]
        else:
            # A narrow allowlist must never acquire every new upstream node.
            if not set(members) <= set(original) & updated_names:
                raise ProfileError(f"组「{name}」的固定成员已下线或所属组已变；请人工处理。")
            pool = members
            fixed_groups.add(name)
        built_groups.append(dict(group, proxies=[selected] + [m for m in pool if m != selected]))
    defaults = {g["name"]: g["proxies"][0] for g in built_groups}
    terminal = selector
    seen = set()
    while terminal in defaults and terminal not in seen:
        seen.add(terminal)
        terminal = defaults[terminal]
    if terminal not in new_nodes:
        raise ProfileError("常规 DNS 所选组最终未指向代理节点，请核对选择链。")
    result = deepcopy(template)
    result.update({"proxies": deepcopy(after["proxies"]), "proxy-groups": built_groups})
    inventory(result)
    return result, sorted(fixed_groups)


def prepare_geodata(profiles, source, work):
    required = set()
    for profile in profiles:
        rules = list(profile.get("rules", []))
        for nested in profile.get("sub-rules", {}).values():
            rules.extend(nested)
        rules = "\n".join(rules).upper()
        if "GEOIP," in rules or profile.get("dns", {}).get("fallback-filter", {}).get("geoip"):
            required.add("geoip.dat" if profile.get("geodata-mode") else "Country.mmdb")
        if ("GEOSITE" in rules or "geosite:" in str(profile.get("dns", {})).lower()
                or profile.get("dns", {}).get("fallback-filter", {}).get("geosite")):
            required.add("geosite.dat")
        if "IP-ASN," in rules:
            required.add("ASN.mmdb")
    for name in required:
        if not (source / name).is_file():
            raise ProfileError(f"请用 --geo-dir 指向已有 {name} 的 Clash 数据目录。")
        shutil.copyfile(source / name, work / name)


def core_version(core):
    try:
        call = subprocess.run([str(core), "-v"], capture_output=True, timeout=10)
    except subprocess.TimeoutExpired:
        raise ProfileError("读取 Mihomo 版本超时，请核对内核路径。") from None
    match = re.search(rb"(?im)^\s*(?:Mihomo(?: Meta)?|Clash Meta)\s+v?(\d+\.\d+\.\d+)", call.stdout)
    if call.returncode or not match:
        raise ProfileError("--core 应指向与正在使用的版本一致的 Mihomo 内核可执行文件。")
    return match[1].decode("ascii")


def validate(core, work, path):
    label = f"{path.parent.name}/{path.name}" if path.parent.name in PLATFORMS else path.name
    try:
        result = subprocess.run([str(core), "-t", "-d", str(work), "-f", str(path)],
                                cwd=work, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=90)
    except subprocess.TimeoutExpired:
        raise ProfileError(f"{label} 的 Mihomo 校验超时，请检查本地 GeoData。") from None
    if result.returncode:
        raise ProfileError(f"{label} 未通过本机 Mihomo 校验。请在私有目录检查内核版本和 GeoData。")


def json_object(files, filename):
    def unique(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise ProfileError(f"{filename} 含重复键，请核对原文件。")
            obj[key] = value
        return obj

    try:
        obj = json.loads(files.get(filename, b"{}"), object_pairs_hook=unique)
    except (ValueError, UnicodeError):
        raise ProfileError(f"{filename} 不是有效的 JSON，请检查编码和语法。") from None
    if not isinstance(obj, dict):
        raise ProfileError(f"{filename} 顶层须为 JSON 对象。")
    return obj


def read_report(files):
    if "report.json" not in files:
        return {}
    report = json_object(files, "report.json")
    version = report.get("format_version", 1)
    if type(version) is not int or version not in (1, 2):
        raise ProfileError("无法读取这个版本的 report.json，请核对上轮报告和工具版本。")

    def is_digest(value):
        return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None

    hashes = report.get("inputs_sha256")
    history = report.get("profiles")
    if (not isinstance(hashes, dict) or not is_digest(hashes.get("native-after.yaml"))
            or not isinstance(history, dict) or not history
            or history.keys() != {v for v in VARIANTS if f"{v}.yaml" in hashes}):
        raise ProfileError("上轮 report.json 缺少有效的原生快照摘要或派生版本记录，请取回完整报告。")
    if "platform" in report and report["platform"] not in PLATFORMS:
        raise ProfileError("上轮 report.json 的目标平台无效。")
    for variant, record in history.items():
        if not isinstance(record, dict) or not is_digest(record.get("sha256")):
            raise ProfileError(f"上轮 report.json 缺少 {variant} 的有效文件摘要。")
        # Reports written by the original single-device updater predate fixed_groups.
        fixed = record.get("fixed_groups", [] if version == 1 else None)
        if not string_list(fixed) or len(set(fixed)) != len(fixed):
            raise ProfileError(f"上轮 report.json 的 {variant} 固定组记录无效。")
    return report


def check_platform_profile(template, platform):
    tun = template.get("tun", {})
    if not isinstance(tun, dict):
        raise ProfileError("模板的 tun 设置应为映射。")
    if platform == "android":
        if tun.get("enable", False) is not False:
            raise ProfileError("Android 模板启用了桌面 TUN，请核对手机专用文件。")
        mobile = template.get("clash-for-android", {})
        if not isinstance(mobile, dict) or mobile.get("append-system-dns", False) is not False:
            raise ProfileError("Android 模板的 append-system-dns 应保持关闭，请核对 DNS 设置。")
    elif platform in ("mac", "windows"):
        if tun.get("enable") is not True or tun.get("auto-route") is not True:
            raise ProfileError("桌面 TUN 模板需要启用 tun.enable 与 tun.auto-route，请核对设备基线。")
        if platform == "windows" and tun.get("strict-route") is not True:
            raise ProfileError("Windows 模板的 tun.strict-route 应为 true，请核对已验收的严格路由设置。")


def input_bytes(path):
    try:
        if not stat.S_ISREG(path.stat().st_mode):
            raise ProfileError(f"{path.name} 应为普通文件。")
        return path.read_bytes()
    except FileNotFoundError:
        if path.is_symlink():
            raise ProfileError(f"{path.name} 指向的文件不存在。") from None
        return None


def snapshot(folder, platforms):
    upstream = input_bytes(folder / "native-after.yaml")
    if upstream is None:
        raise ProfileError("缺少更新后的原生 native-after.yaml。")
    inputs = {}
    for platform in platforms:
        files = {}
        for name in ("native-before.yaml", "selections.json", "report.json", *(f"{v}.yaml" for v in VARIANTS)):
            data = input_bytes(folder / platform / name)
            if data is not None:
                files[name] = data
        inputs[platform] = files
    return upstream, inputs


def build_candidates(files, after, after_raw, platform, require_both, previous):
    if "native-before.yaml" not in files:
        raise ProfileError("缺少更新前的原生 native-before.yaml。")
    variants = [v for v in VARIANTS if f"{v}.yaml" in files]
    if require_both and len(variants) != len(VARIANTS):
        missing = [f"{v}.yaml" for v in VARIANTS if v not in variants]
        raise ProfileError("双版本更新缺少 " + "、".join(missing) + "。请补齐对应的旧派生文件。")
    if not variants:
        raise ProfileError("请放入已验收的 dns-follow.yaml 或 ipv4.yaml。")
    choices = json_object(files, "selections.json")
    if not choices.keys() <= set(variants):
        raise ProfileError("选点 JSON 须按实际提供的版本列出。")
    previous_platform = previous.get("platform")
    if previous_platform and platform and platform != previous_platform:
        raise ProfileError("设备目录与上轮 report.json 的平台不一致。")
    platform = platform or previous_platform
    baseline = files["native-before.yaml"]
    if previous and previous["inputs_sha256"]["native-after.yaml"] != hashlib.sha256(baseline).hexdigest():
        raise ProfileError("旧原生与上轮报告记录的基线不一致，请核对 native-before.yaml。")
    state = check_upstream(parse_yaml(baseline), after)
    old, new = state[0], state[2]
    report = {
        "format_version": 2,
        "nodes_added": len(new.keys() - old.keys()), "nodes_removed": len(old.keys() - new.keys()),
        "nodes_changed": sum(signature(old[k]) != signature(new[k]) for k in old.keys() & new.keys()),
        "inputs_sha256": {n: hashlib.sha256(raw).hexdigest() for n, raw in files.items()},
        "profiles": {},
    }
    report["inputs_sha256"]["native-after.yaml"] = hashlib.sha256(after_raw).hexdigest()
    if platform:
        report["platform"] = platform
    built = {}
    for variant in variants:
        last = previous.get("profiles", {}).get(variant, {})
        template = parse_yaml(files[f"{variant}.yaml"])
        if platform:
            check_platform_profile(template, platform)
        profile, fixed = refresh_with_policy(template, variant, choices.get(variant, {}), state, after,
                                             last.get("fixed_groups", []))
        built[variant] = profile
        report["profiles"][variant] = {
            "fixed_groups": fixed, "rules": len(profile["rules"]),
            "selections": {g["name"]: g["proxies"][0] for g in profile["proxy-groups"]},
        }
    return built, report


def check_platform_templates(inputs, previous):
    # Users can edit a local template. Catch the identifiable mix-up without
    # blocking an intentional rule change or a different YAML formatting style.
    for variant in VARIANTS:
        hashes = {p: previous[p].get("profiles", {}).get(variant, {}).get("sha256") for p in inputs}
        name = f"{variant}.yaml"
        for platform, files in inputs.items():
            if name not in files:
                continue  # build_candidates reports the missing file and platform.
            actual = hashlib.sha256(files[name]).hexdigest()
            if hashes[platform] and hashes[platform] != actual and actual in hashes.values():
                raise ProfileError(f"{platform}/{name} 与另一平台的上轮产物相同，请核对模板位置。")


def write_private(path, content):
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_BINARY", 0)
    with os.fdopen(os.open(path, flags, 0o600), "wb") as stream:
        stream.write(content)


def run(folder, core, geo, *, require_both=False, all_platforms=False, platform=None):
    if platform is not None and (platform not in PLATFORMS or all_platforms):
        raise ProfileError("请选择单一目标平台或 --all-platforms。")
    folder = folder.resolve()
    core = core.resolve(strict=True)
    platforms = PLATFORMS if all_platforms else ("",)
    after_raw, inputs = snapshot(folder, platforms)
    after = parse_yaml(after_raw)
    batches = {}
    previous = {}
    for device, files in inputs.items():
        try:
            previous[device] = read_report(files)
        except ProfileError as exc:
            if device:
                raise ProfileError(f"{device}/report.json：{exc}") from None
            raise
    if all_platforms:
        check_platform_templates(inputs, previous)
    for device, files in inputs.items():
        target = device or platform
        try:
            batches[device] = build_candidates(files, after, after_raw, target,
                                               require_both or all_platforms, previous[device])
        except ProfileError as exc:
            if target:
                raise ProfileError(f"{target}：{exc}") from None
            raise

    version = core_version(core)
    with tempfile.TemporaryDirectory(dir=folder, prefix=".refresh-") as temp:
        work = Path(temp)
        stage = work / "ready"
        stage.mkdir(mode=0o700)
        prepare_geodata((p for built, _ in batches.values() for p in built.values()), geo, work)
        for platform, (built, report) in batches.items():
            output = stage / platform
            if platform:
                output.mkdir(mode=0o700)
            report["mihomo_version"] = version
            for variant, profile in built.items():
                path = output / f"{variant}.yaml"
                content = yaml.safe_dump(profile, allow_unicode=True, sort_keys=False).encode("utf-8")
                write_private(path, content)
                saved = path.read_bytes()
                parsed = parse_yaml(saved)
                if signature(parsed) != signature(profile) or dns_policy_order(parsed) != dns_policy_order(profile):
                    raise ProfileError("候选写回校验失败。")
                validate(core, work, path)
                report["profiles"][variant]["sha256"] = hashlib.sha256(saved).hexdigest()
            write_private(output / "report.json", json.dumps(report, ensure_ascii=False, indent=2).encode("utf-8"))
            write_private(output / "native-before.yaml", after_raw)
            if "selections.json" in inputs[platform]:
                write_private(output / "selections.json", inputs[platform]["selections.json"])
        if snapshot(folder, platforms) != (after_raw, inputs):
            raise ProfileError("校验期间输入发生变化，请重新生成。")
        dest = folder / ("candidates-" + work.name[len(".refresh-"):])
        if dest.exists():
            raise ProfileError("输出目录已存在，请重试。")
        stage.rename(dest)
    return dest


def main():
    parser = argparse.ArgumentParser(description="从原生更新前后快照和现有派生配置生成新候选。")
    parser.add_argument("folder", type=Path, help="私有输入目录")
    parser.add_argument("--core", type=Path, required=True, help="本机实际 Mihomo 可执行文件")
    parser.add_argument("--geo-dir", type=Path, required=True, help="已有 GeoData 的目录")
    parser.add_argument("--require-both", action="store_true", help="两份派生模板必须齐全才生成候选")
    target = parser.add_mutually_exclusive_group()
    target.add_argument("--platform", choices=PLATFORMS, help="单平台生成时核对该设备的模板设置")
    target.add_argument("--all-platforms", action="store_true", help="从 mac、windows、android 子目录整批生成六份")
    args = parser.parse_args()
    os.umask(0o077)
    try:
        dest = run(args.folder, args.core, args.geo_dir.resolve(), require_both=args.require_both,
                   all_platforms=args.all_platforms, platform=args.platform)
    except ProfileError as exc:
        print(f"停止：{exc}", file=sys.stderr)
        return 1
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError, subprocess.TimeoutExpired):
        print("停止：请在本地检查输入格式、文件路径、权限和校验内核。", file=sys.stderr)
        return 1
    print(f"候选已通过 Mihomo 静态校验：{dest}")
    print("查看相应平台的 report.json，再逐份导入新本地配置并验收实际网络。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
