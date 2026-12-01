#!/usr/bin/env python3
"""Offline structured YAML merge. Never loads a profile or changes networking."""

import argparse
import copy
import os
from pathlib import Path
import sys
import tempfile

import yaml


class ProfileError(Exception):
    pass


STRING_CREDENTIALS = {"password", "username", "uuid", "psk", "private-key", "auth-str", "token", "client-secret"}


class UniqueLoader(yaml.SafeLoader):
    def compose_node(self, parent, index):
        if self.check_event(yaml.AliasEvent):
            raise ProfileError("请先在本地展开 YAML 别名。")
        return super().compose_node(parent, index)


def unique_mapping(loader, node, deep=False):
    result = {}
    for key_node, value_node in node.value:
        # Require explicit keys: YAML merge keys can conceal duplicate settings.
        if key_node.tag == "tag:yaml.org,2002:merge":
            raise ProfileError("不接受 YAML 的 << 合并键；请先展开成明确字段。")
        key = loader.construct_object(key_node, deep=deep)
        if not isinstance(key, str) or key in result:
            raise ProfileError("存在重复键或非字符串键；请在本地编辑器检查 YAML。")
        result[key] = loader.construct_object(value_node, deep=deep)
    return result


UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, unique_mapping)


def parse_yaml(raw):
    try:
        value = yaml.load(raw, Loader=UniqueLoader)
    except (yaml.YAMLError, ValueError, OverflowError, KeyError, TypeError, AttributeError, RecursionError):
        # Parser errors may contain subscription credentials. Do not echo them.
        raise ProfileError("无法读取 YAML；请在本地检查路径、UTF-8 编码和语法。") from None
    if not isinstance(value, dict):
        raise ProfileError("配置顶层必须是 YAML 映射。")
    if isinstance(value.get("proxies"), list):
        for node in value["proxies"]:
            # An unquoted numeric password can lose leading zeros on reserialization.
            if isinstance(node, dict) and any(not isinstance(node[k], str) for k in node.keys() & STRING_CREDENTIALS):
                raise ProfileError("节点凭据被 YAML 识别为非文本。请核对原值并用引号明确写成字符串。")
    return value


def read_yaml(path):
    return parse_yaml(path.read_bytes())


def string_list(value):
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def merge(source, overlay):
    """Mappings merge; explicit lists replace except these additive lists."""
    additive = {("dns", "fake-ip-filter"), ("tun", "dns-hijack")}

    def walk(old, new, path=()):
        result = copy.deepcopy(old)
        for key, value in new.items():
            here = path + (key,)
            if here == ("rules",):
                if not string_list(value) or not string_list(old.get(key, [])):
                    raise ProfileError("rules 必须是字符串列表。")
                # Preserve every original rule, including order and duplicates.
                result[key] = copy.deepcopy(value) + copy.deepcopy(old.get(key, []))
            elif here in additive:
                if not string_list(value) or not string_list(old.get(key, [])):
                    raise ProfileError("fake-ip-filter / dns-hijack 必须是字符串列表。")
                previous = old.get(key, [])
                result[key] = copy.deepcopy(previous) + [x for x in value if x not in previous]
            elif isinstance(value, dict):
                previous = old.get(key, {})
                if not isinstance(previous, dict):
                    raise ProfileError("待合并字段类型冲突；请检查源文件和片段。")
                result[key] = walk(previous, value, here)
            else:
                result[key] = copy.deepcopy(value)
        return result

    return walk(source, overlay)


def enable_ipv4_profile(candidate, selector):
    domains = ("claude.ai", "anthropic.com", "claude.com", "claudeusercontent.com",
               "challenges.cloudflare.com", "dnstest.dev")
    subrules = candidate.setdefault("sub-rules", {})
    expected = [f"IP-CIDR,0.0.0.0/0,{selector},no-resolve", "MATCH,REJECT"]
    if not isinstance(subrules, dict) or subrules.get("Claude-IPv4", expected) != expected:
        raise ProfileError("源文件已有不同的 Claude-IPv4 子规则，请先核对。")
    subrules["Claude-IPv4"] = expected
    condition = ",".join(f"(DOMAIN-SUFFIX,{domain})" for domain in domains)
    candidate["rules"][:0] = [f"SUB-RULE,(OR,({condition})),Claude-IPv4",
                             "IP-CIDR6,2000::/3,REJECT,no-resolve"]
    candidate["dns"]["enhanced-mode"] = "normal"
    sniffer = candidate.setdefault("sniffer", {})
    if not isinstance(sniffer, dict) or not isinstance(sniffer.get("sniff", {}), dict):
        raise ProfileError("请先核对 sniffer 与各协议的配置格式。")
    sniffer.update({"enable": True, "parse-pure-ip": True, "override-destination": False})
    protocols = sniffer.setdefault("sniff", {})
    for protocol, ports in (("HTTP", [80, 443]), ("TLS", [443]), ("QUIC", [443])):
        options = protocols.setdefault(protocol, {})
        if not isinstance(options, dict):
            raise ProfileError("嗅探协议设置格式异常。")
        options.setdefault("ports", ports)
        options["override-destination"] = False


def build(source, overlay, selector, platform="mac", variant="dns-follow"):
    if not selector or any(c in selector for c in ",#&=\r\n"):
        raise ProfileError("选择组不能为空或含逗号、#、&、=、换行，请使用可用于规则和 DNS 的组名。")
    groups = source.get("proxy-groups", [])
    if not isinstance(groups, list) or not all(isinstance(g, dict) for g in groups):
        raise ProfileError("源文件 proxy-groups 不是有效列表。")
    matches = [g for g in groups if g.get("name") == selector]
    if len(matches) != 1 or matches[0].get("type") != "select":
        raise ProfileError("请从源文件选择唯一的手动 select 组；不能填节点名或自动组。")
    if not source.get("proxies") and not source.get("proxy-providers"):
        raise ProfileError("源文件没有节点或 provider；配置片段不能用作完整订阅。")
    if not string_list(source.get("rules")) or not source["rules"]:
        raise ProfileError("源文件需要完整的 rules 列表；不要用空配置继续。")
    # The helper accepts a policy fragment, not a second full subscription.
    if set(overlay) - {"mode", "ipv6", "dns", "tun", "rules"}:
        raise ProfileError("片段只接受 mode / ipv6 / dns / tun / rules，不能替换节点或代理组。")

    def replace(value):
        if isinstance(value, str):
            return value.replace("REPLACE_WITH_SELECTOR", selector)
        if isinstance(value, list):
            return [replace(v) for v in value]
        if isinstance(value, dict):
            return {k: replace(v) for k, v in value.items()}
        return value

    candidate = merge(source, replace(overlay))
    for key in list(candidate):
        if key.startswith(("external-controller", "external-ui")) or key == "secret":
            del candidate[key]
    candidate["allow-lan"] = False
    if candidate.get("mode") != "rule" or candidate.get("ipv6") is not False:
        raise ProfileError("片段必须设置 mode: rule 和 ipv6: false。")
    dns = candidate.get("dns", {})
    tun = candidate.get("tun", {})
    if not isinstance(dns, dict) or not isinstance(tun, dict):
        raise ProfileError("dns / tun 必须是映射。")
    if dns.get("enable") is not True or dns.get("ipv6") is not False or dns.get("enhanced-mode") != "fake-ip":
        raise ProfileError("本流程要求开启 DNS、关闭 DNS IPv6 并使用 fake-ip。")
    if dns.get("nameserver") != [f"https://1.1.1.1/dns-query#{selector}"]:
        raise ProfileError("本流程要求 nameserver 使用绑定所选组的 Cloudflare DoH。")
    if not dns.get("proxy-server-nameserver"):
        raise ProfileError("缺少独立的节点引导解析器。")
    if platform == "android":
        candidate.pop("tun", None)
        mobile = candidate.setdefault("clash-for-android", {})
        if not isinstance(mobile, dict):
            raise ProfileError("Android 覆写字段格式异常。")
        mobile["append-system-dns"] = False
    elif tun.get("enable") is not True or tun.get("auto-route") is not True:
        raise ProfileError("本流程要求开启 TUN 和自动路由。")
    if platform == "windows":
        tun["strict-route"] = True
    if variant == "ipv4":
        enable_ipv4_profile(candidate, selector)
    return candidate


def write_new(path, candidate):
    # Publish only a fully written file; never truncate an existing candidate.
    content = yaml.safe_dump(candidate, allow_unicode=True, sort_keys=False)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                         prefix=".manual-profile-", suffix=".tmp", delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        try:
            os.link(temporary, path)
        except FileExistsError:
            raise ProfileError("输出文件已存在；请使用新的候选文件名。") from None
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description="离线合并人工配置候选；不联网、不加载、不修改系统。")
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--overlay", type=Path, required=True)
    parser.add_argument("--selector", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--platform", choices=("mac", "windows", "android"), default="mac")
    parser.add_argument("--variant", choices=("dns-follow", "ipv4"), default="dns-follow")
    args = parser.parse_args()
    try:
        candidate = build(read_yaml(args.source), read_yaml(args.overlay), args.selector, args.platform, args.variant)
        write_new(args.output, candidate)
    except (ProfileError, OSError, RecursionError) as exc:
        message = str(exc) if isinstance(exc, ProfileError) else "文件操作失败或 YAML 结构过深；请检查本地文件与权限。"
        print(f"停止：{message}", file=sys.stderr)
        return 1
    print("已生成本地候选。下一步用当前 Mihomo 校验，再按设备手册导入。")
    print("必须人工审查：DNS policy / fallback、TUN 排除项、直连规则、GUI 覆写、最终组选点。")
    print("继续 docs/manual-setup.md 的内核校验及设备验收；本结果不是网络通过证明。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
