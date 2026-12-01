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
import subprocess
import sys
import tempfile

import yaml

from build_manual_profile import ProfileError, parse_yaml

VARIANTS = {"dns-follow": "fake-ip", "ipv4": "normal"}
BUILTINS = {"DIRECT", "REJECT", "REJECT-DROP", "PASS", "COMPATIBLE", "GLOBAL"}


def without(mapping, keys):
    return {k: v for k, v in mapping.items() if k not in keys}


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
               (k not in before or k not in after or before[k] != after[k])}
    if changed:
        area = "分流规则" if "rules" in changed else "DNS 或其他顶层设置"
        raise ProfileError(f"原生订阅的{area}有变化，请用本地比较工具复核两个版本。")
    known = {p["type"] for p in old_nodes.values()}
    for name, node in new_nodes.items():
        if (node["type"] not in known or node["type"].lower() in {"direct", "reject", "pass", "dns", "compatible"}
                or (name in old_nodes and node["type"] != old_nodes[name]["type"])):
            raise ProfileError("节点协议或出站类型有变，需复核。")
    if old_groups.keys() != new_groups.keys():
        raise ProfileError("原生代理组新增、删除或改名，需复核。")
    stable = (old_nodes.keys() & new_nodes.keys()) | old_groups.keys() | BUILTINS
    for name, old in old_groups.items():
        new = new_groups[name]
        if (without(old, {"proxies"}) != without(new, {"proxies"})
                or [m for m in old["proxies"] if m in stable] != [m for m in new["proxies"] if m in stable]):
            raise ProfileError("原生组策略、已有成员归属或相对顺序有变化，需复核。")
    return old_nodes, old_groups, new_nodes, new_groups


def check_template_nodes(nodes, old_nodes):
    # A previously exported pool can differ only in the names of quota labels.
    # Compare full records for shared names and multisets of unnamed records for the rest.
    def payloads(pool, keys):
        return Counter(json.dumps(without(pool[k], {"name"}), sort_keys=True) for k in keys)
    if (any(nodes[k] != old_nodes[k] for k in nodes.keys() & old_nodes.keys())
            or payloads(nodes, nodes.keys() - old_nodes.keys()) != payloads(old_nodes, old_nodes.keys() - nodes.keys())):
        raise ProfileError("派生节点数据与旧原生基线不对应。请核对源文件或审查节点定制。")


def refresh(template, variant, choices, state, after):
    old_nodes, old_groups, new_nodes, new_groups = state
    nodes, groups = inventory(template)
    check_template_nodes(nodes, old_nodes)
    if template.get("mode") != "rule" or template.get("ipv6") is not False:
        raise ProfileError("模板的规则模式或 IPv6 与此流程不一致。")
    dns = template.get("dns", {})
    if not isinstance(dns, dict) or dns.get("enhanced-mode") != VARIANTS[variant] or dns.get("ipv6") is not False:
        raise ProfileError("模板 DNS 模式与文件名不符，请核对 DNS 跟随版 / IPv4 版。")
    if variant == "ipv4" and (not template.get("sub-rules") or not template.get("sniffer", {}).get("enable")):
        raise ProfileError("IPv4 模板缺少嗅探或目标子规则。")
    if not isinstance(choices, dict) or not choices.keys() <= groups.keys() or groups.keys() != old_groups.keys():
        raise ProfileError("模板或选点文件的组名与原生基线不匹配。")
    if any(k == "secret" or k.startswith(("external-controller", "external-ui")) for k in template):
        raise ProfileError("请使用本地订阅原件作为模板；其中存在 GUI 控制字段。")

    built_groups = []
    for name, group in groups.items():
        members = group["proxies"]
        original = old_groups[name]["proxies"]
        updated = new_groups[name]["proxies"]
        selected = choices.get(name, members[0])
        if selected not in members or selected not in updated:
            raise ProfileError(f"组「{name}」的已选成员下线、改名或不在该组；请人工选点。")
        full_pool = (nodes.keys() <= set(members) and old_nodes.keys() <= set(original)
                     and set(members) - nodes.keys() == set(original) - old_nodes.keys())
        if full_pool or set(members) == set(original):
            retained = [m for m in members if m in updated]
            pool = retained + [m for m in updated if m not in retained]
        else:
            # A narrow allowlist must never acquire every new upstream node.
            if not set(members) <= set(original) & set(updated):
                raise ProfileError(f"组「{name}」的固定成员已下线或所属组已变；请人工处理。")
            pool = members
        built_groups.append(dict(group, proxies=[selected] + [m for m in pool if m != selected]))
    result = deepcopy(template)
    result.update({"proxies": deepcopy(after["proxies"]), "proxy-groups": built_groups})
    inventory(result)
    return result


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
    call = subprocess.run([str(core), "-v"], capture_output=True, timeout=10)
    match = re.search(rb"(?im)^\s*(?:Mihomo(?: Meta)?|Clash Meta)\s+v?(\d+\.\d+\.\d+)", call.stdout)
    if call.returncode or not match:
        raise ProfileError("--core 应指向与正在使用的版本一致的 Mihomo 内核可执行文件。")
    return match[1].decode("ascii")


def validate(core, work, path):
    result = subprocess.run([str(core), "-t", "-d", str(work), "-f", str(path)],
                            cwd=work, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=90)
    if result.returncode:
        raise ProfileError(f"{path.name} 未通过本机 Mihomo 校验。请在私有目录检查内核版本和 GeoData。")


def run(folder, core, geo, *, require_both=False):
    folder = folder.resolve()
    core = core.resolve(strict=True)
    def snapshot():
        names = ["native-before.yaml", "native-after.yaml", "selections.json",
                 *(f"{variant}.yaml" for variant in VARIANTS)]
        return {n: (folder / n).read_bytes() for n in names if (folder / n).is_file()}

    files = snapshot()
    if not {"native-before.yaml", "native-after.yaml"} <= files.keys():
        raise ProfileError("缺少更新前或更新后的原生 YAML。")
    if require_both:
        missing = [f"{v}.yaml" for v in VARIANTS if f"{v}.yaml" not in files]
        if missing:
            raise ProfileError("双版本更新缺少 " + "、".join(missing) + "。请补齐对应的旧派生文件。")
    before = parse_yaml(files["native-before.yaml"])
    after = parse_yaml(files["native-after.yaml"])
    state = check_upstream(before, after)
    variants = [v for v in VARIANTS if f"{v}.yaml" in files]
    if not variants:
        raise ProfileError("请放入已验收的 dns-follow.yaml 或 ipv4.yaml。")
    choices = json.loads(files.get("selections.json", b"{}"))
    if not isinstance(choices, dict) or not choices.keys() <= set(variants):
        raise ProfileError("选点 JSON 须按实际提供的版本列出。")
    built = {v: refresh(parse_yaml(files[f"{v}.yaml"]), v, choices.get(v, {}), state, after) for v in variants}
    old, new = state[0], state[2]
    report = {"mihomo_version": core_version(core),
              "nodes_added": len(new.keys() - old.keys()), "nodes_removed": len(old.keys() - new.keys()),
              "nodes_changed": sum(old[k] != new[k] for k in old.keys() & new.keys()),
              "inputs_sha256": {n: hashlib.sha256(raw).hexdigest() for n, raw in files.items()},
              "profiles": {}}
    with tempfile.TemporaryDirectory(dir=folder, prefix=".refresh-") as temp:
        work = Path(temp)
        stage = work / "ready"
        stage.mkdir(mode=0o700)
        prepare_geodata(built.values(), geo, work)
        for variant, profile in built.items():
            path = stage / f"{variant}.yaml"
            path.write_text(yaml.safe_dump(profile, allow_unicode=True, sort_keys=False), encoding="utf-8")
            if parse_yaml(path.read_bytes()) != profile:
                raise ProfileError("候选写回校验失败。")
            validate(core, work, path)
            report["profiles"][variant] = {"rules": len(profile["rules"]),
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "selections": {g["name"]: g["proxies"][0] for g in profile["proxy-groups"]}}
        (stage / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        (stage / "native-before.yaml").write_bytes(files["native-after.yaml"])
        if "selections.json" in files:
            (stage / "selections.json").write_bytes(files["selections.json"])
        if snapshot() != files:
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
    args = parser.parse_args()
    os.umask(0o077)
    try:
        dest = run(args.folder, args.core, args.geo_dir.resolve(), require_both=args.require_both)
    except ProfileError as exc:
        print(f"停止：{exc}", file=sys.stderr)
        return 1
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError, subprocess.TimeoutExpired):
        print("停止：请在本地检查输入格式、文件路径、权限和校验内核。", file=sys.stderr)
        return 1
    print(f"候选已通过 Mihomo 静态校验：{dest}")
    print("查看目录中的 report.json，再逐份导入新本地配置并验收实际网络。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
