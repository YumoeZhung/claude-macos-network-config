import copy
import hashlib
import io
import json
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
from pathlib import Path
from threading import Barrier
from unittest.mock import patch

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import refresh_profiles as tool


def node(name):
    return {"name": name, "type": "ss", "server": "example.invalid", "port": 443,
            "password": "synthetic-only", "cipher": "aes-128-gcm"}


class RefreshTests(unittest.TestCase):
    def setUp(self):
        self.base = {"proxies": [node(n) for n in ("one", "two", "retired")],
                     "proxy-groups": [{"name": "select", "type": "select", "proxies": ["one", "two", "retired"]}],
                     "rules": ["MATCH,select"]}
        self.fresh = copy.deepcopy(self.base)
        self.fresh["proxies"][-1] = node("new")
        self.fresh["proxies"][1]["password"] = "rotated-test"
        self.fresh["proxy-groups"][0]["proxies"][-1] = "new"
        self.template = dict(copy.deepcopy(self.base), mode="rule", ipv6=False,
                             dns={"enable": True, "enhanced-mode": "fake-ip", "ipv6": False,
                                  "nameserver": ["https://1.1.1.1/dns-query#select"],
                                  "proxy-server-nameserver": ["192.0.2.53"]},
                             rules=["DOMAIN,example.org,DIRECT", "DOMAIN,example.org,DIRECT", "MATCH,select"])
        self.state = tool.check_upstream(self.base, self.fresh)

    def test_full_group_rotates_credentials_and_members_without_editing_rules(self):
        result = tool.refresh(self.template, "dns-follow", {"select": "two"}, self.state, self.fresh)
        self.assertEqual(result["proxy-groups"][0]["proxies"], ["two", "one", "new"])
        self.assertEqual(result["proxies"], self.fresh["proxies"])
        self.assertEqual(result["rules"], self.template["rules"])
        self.assertEqual(result["dns"], self.template["dns"])
        self.assertEqual(self.template["proxies"][1]["password"], "synthetic-only")

    def test_fixed_group_preserves_whitelist(self):
        self.template["proxy-groups"][0]["proxies"] = ["two", "one"]
        result = tool.refresh(self.template, "dns-follow", {}, self.state, self.fresh)
        self.assertEqual(result["proxy-groups"][0]["proxies"], ["two", "one"])
        self.template["proxy-groups"][0]["proxies"] = ["two", "retired"]
        with self.assertRaises(tool.ProfileError):
            tool.refresh(self.template, "dns-follow", {}, self.state, self.fresh)

    def test_selected_member_disappears(self):
        with self.assertRaises(tool.ProfileError):
            tool.refresh(self.template, "dns-follow", {"select": "retired"}, self.state, self.fresh)

    def test_old_quota_label_allowed_only_with_same_node_data(self):
        self.template["proxies"][-1]["name"] = "historical-label"
        self.template["proxy-groups"][0]["proxies"][-1] = "historical-label"
        result = tool.refresh(self.template, "dns-follow", {}, self.state, self.fresh)
        self.assertIn("new", result["proxy-groups"][0]["proxies"])
        self.template["proxies"][-1]["port"] = 80
        with self.assertRaises(tool.ProfileError):
            tool.refresh(self.template, "dns-follow", {}, self.state, self.fresh)

    def test_rejects_upstream_policy_drift_and_ambiguous_data(self):
        for change in (
            lambda p: p["rules"].insert(0, "DOMAIN,example.org,DIRECT"),
            lambda p: p.update(dns={"enable": False}),
            lambda p: p["proxy-groups"][0]["proxies"].reverse(),
            lambda p: p["proxy-groups"][0]["proxies"].insert(0, "DIRECT"),
            lambda p: p["proxies"][0].update(type="direct"),
            lambda p: p["proxies"][0].update({"dialer-proxy": "two"}),
            lambda p: p["proxies"][-1].update({"interface-name": "other-interface"}),
            lambda p: p["proxies"].append(p["proxies"][0]),
            lambda p: p.update({"proxy-providers": {"dynamic": {}}}),
        ):
            candidate = copy.deepcopy(self.fresh)
            change(candidate)
            with self.subTest(change=change), self.assertRaises(tool.ProfileError):
                tool.check_upstream(self.base, candidate)

    def test_template_variant_checked(self):
        with self.assertRaises(tool.ProfileError):
            tool.refresh(self.template, "ipv4", {}, self.state, self.fresh)

    def redesigned_source(self):
        native = copy.deepcopy(self.fresh)
        native["proxies"][0] = {"name": "one", "type": "anytls", "server": "secret.example.invalid",
                                "port": 443, "password": "private-rotated", "skip-cert-verify": True}
        native["proxy-groups"] = [{"name": "upstream-new", "type": "select", "proxies": ["two", "one", "new"]}]
        native["rule-providers"] = {"private-provider": {"type": "http", "url": "https://example.invalid/private"}}
        native["rules"] = ["RULE-SET,private-provider,upstream-new", "MATCH,upstream-new"]
        return native

    def test_reviewed_catalog_preserves_local_policies_and_next_baseline(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(tool, "core_version", return_value="1.19.32"), \
                patch.object(tool, "validate") as validate:
            root = Path(tmp)
            self.write_batch(root)
            native = self.redesigned_source()
            raw = yaml.safe_dump(native).encode()
            (root / "native-after.yaml").write_bytes(raw)
            digest = hashlib.sha256(raw).hexdigest()
            for device in tool.PLATFORMS:
                f = root / device / "ipv4.yaml"
                template = tool.parse_yaml(f.read_bytes())
                template["proxy-groups"][0]["proxies"] = ["two", "one"]
                f.write_text(yaml.safe_dump(template), encoding="utf-8")
            with self.assertRaisesRegex(tool.ProfileError, "provider"):
                tool.run(root, Path(sys.executable), root, all_platforms=True)
            with self.assertRaisesRegex(tool.ProfileError, "SHA-256"):
                tool.run(root, Path(sys.executable), root, all_platforms=True, reviewed_node_pool="0" * 64)
            self.assertFalse(list(root.glob("candidates-*")))
            out = tool.run(root, Path(sys.executable), root, all_platforms=True, reviewed_node_pool=digest)
            self.assertEqual(validate.call_count, 6)
            for device in tool.PLATFORMS:
                self.assertEqual(json.loads((out / device / "report.json").read_bytes())["update_policy"], "local-groups")
                for variant in tool.VARIANTS:
                    source = tool.parse_yaml((root / device / (variant + ".yaml")).read_bytes())
                    result = tool.parse_yaml((out / device / (variant + ".yaml")).read_bytes())
                    members = ["one", "two", "new"] if variant == "dns-follow" else ["two", "one"]
                    self.assertEqual(result["proxy-groups"], [dict(source["proxy-groups"][0], proxies=members)])
                    self.assertEqual(result["proxies"], native["proxies"])
                    self.assertEqual(tool.without(result, {"proxies", "proxy-groups"}),
                                     tool.without(source, {"proxies", "proxy-groups"}))
            (out / "native-after.yaml").write_bytes(raw)
            with self.assertRaisesRegex(tool.ProfileError, "上轮选择"):
                tool.run(out, Path(sys.executable), root, all_platforms=True)
            again = tool.run(out, Path(sys.executable), root, all_platforms=True, reviewed_node_pool=digest.upper())
            for f in out.glob("*/*.yaml"):
                self.assertEqual(f.read_bytes(), (again / f.relative_to(out)).read_bytes())

    def test_reviewed_catalog_rejects_dynamic_nodes_and_unreviewed_options(self):
        for change in (
            lambda p: p.update({"proxy-providers": {"dynamic": {}}}),
            lambda p: p.update({"proxy-providers": []}),
            lambda p: p["proxies"][0].update({"dialer-proxy": "two"}),
            lambda p: p["proxies"][0].update({"type": "direct"}),
            lambda p: p["proxies"][0].update({"skip-cert-verify": "false"}),
            lambda p: p["proxies"][0].update({"alpn": "h2"}),
            lambda p: p["proxies"][0].update({"password": ""}),
            lambda p: p["proxies"][0].update({"port": 65536}),
            lambda p: p["proxies"].append(dict(p["proxies"][1])),
        ):
            native = self.redesigned_source()
            change(native)
            with self.subTest(change=change), self.assertRaises(tool.ProfileError):
                tool.reviewed_nodes(native)
        ssr = dict(node("demo"), type="ssr", protocol="origin", obfs="plain", protocolparam="a", port="443")
        ssr["protocol-param"] = "a"
        self.assertEqual(tool.reviewed_nodes({"proxies": [ssr]})["demo"], ssr)
        ssr["protocol-param"] = "b"
        with self.assertRaisesRegex(tool.ProfileError, "两种拼写"):
            tool.reviewed_nodes({"proxies": [ssr]})

    def test_reviewed_catalog_stops_on_retired_selection_or_fixed_member(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.write_inputs(root)
            raw = yaml.safe_dump(self.redesigned_source()).encode()
            (root / "native-after.yaml").write_bytes(raw)
            fixed = root / "ipv4.yaml"
            profile = tool.parse_yaml(fixed.read_bytes())
            profile["proxy-groups"][0]["proxies"] = ["two", "retired"]
            fixed.write_text(yaml.safe_dump(profile), encoding="utf-8")
            choices = root / "selections.json"
            for overrides, message in (({}, "固定成员"), ({"dns-follow": {"select": "retired"}}, "已选成员")):
                choices.write_text(json.dumps(overrides))
                with self.assertRaisesRegex(tool.ProfileError, message):
                    tool.run(root, Path(sys.executable), root, require_both=True,
                             reviewed_node_pool=hashlib.sha256(raw).hexdigest())
                self.assertFalse(list(root.glob("candidates-*")))

    def test_inspection_uses_real_structure_without_printing_private_values(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()) as output:
            root = Path(tmp)
            self.write_inputs(root)
            native = self.redesigned_source()
            native["proxies"][-1]["type"] = "private-unknown-protocol"
            raw = yaml.safe_dump(native).encode()
            (root / "native-after.yaml").write_bytes(raw)
            tool.inspect_update(root, ("",))
            stats, digest = output.getvalue().split("本机复核用 SHA-256：")
            self.assertEqual(digest.strip(), hashlib.sha256(raw).hexdigest())
            summary = json.loads(stats)
            self.assertEqual(summary["新原生"]["规则提供方"], 1)
            self.assertEqual(summary["新原生"]["节点协议"], {"anytls": 1, "ss": 1, "其他": 1})
            self.assertEqual(summary["各端"]["本端"]["同名记录变更"], 2)
            for value in ("private", "example.invalid", "upstream-new", "retired"):
                self.assertNotIn(value, stats)
            self.assertFalse(list(root.glob("candidates-*")))

    def write_inputs(self, folder):
        ipv4 = copy.deepcopy(self.template)
        ipv4["dns"]["enhanced-mode"] = "normal"
        ipv4["sniffer"] = {"enable": True, "parse-pure-ip": True, "override-destination": False,
                           "sniff": {"TLS": {"ports": [443]}}}
        ipv4["sub-rules"] = {"Claude-IPv4": ["IP-CIDR,0.0.0.0/0,select,no-resolve", "MATCH,REJECT"]}
        ipv4["rules"].insert(0, "SUB-RULE,(OR,((DOMAIN-SUFFIX,anthropic.com),(DOMAIN-SUFFIX,claude.ai),"
                             "(DOMAIN-SUFFIX,claude.com))),Claude-IPv4")
        for name, data in (("native-before", self.base), ("native-after", self.fresh),
                           ("dns-follow", self.template), ("ipv4", ipv4)):
            (folder / f"{name}.yaml").write_text(yaml.safe_dump(data), encoding="utf-8")

    def test_two_outputs_next_baseline_and_failure_is_atomic(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(tool, "core_version", return_value="1.19.0"):
            folder = Path(temp)
            self.write_inputs(folder)
            choices = {"dns-follow": {"select": "two"}, "ipv4": {"select": "one"}}
            (folder / "selections.json").write_text(json.dumps(choices), encoding="utf-8")
            inputs = {p.name: p.read_bytes() for p in folder.iterdir()}
            with patch.object(tool, "validate", side_effect=[None, tool.ProfileError("test")]):
                with self.assertRaises(tool.ProfileError):
                    tool.run(folder, Path(sys.executable), folder, require_both=True)
            self.assertEqual({p.name: p.read_bytes() for p in folder.iterdir()}, inputs)
            with patch.object(tool, "validate") as validate:
                output = tool.run(folder, Path(sys.executable), folder, require_both=True)
                self.assertEqual(validate.call_count, 2)
                again = tool.run(folder, Path(sys.executable), folder, require_both=True)
            self.assertNotEqual(output, again)
            self.assertEqual((output / "native-before.yaml").read_bytes(), inputs["native-after.yaml"])
            for name in ("dns-follow.yaml", "ipv4.yaml", "report.json"):
                self.assertEqual((output / name).read_bytes(), (again / name).read_bytes())
            report = json.loads((output / "report.json").read_text())
            self.assertEqual(report["nodes_changed"], 1)
            self.assertNotIn("rotated-test", json.dumps(report))
            self.assertEqual(json.loads((output / "selections.json").read_text()), choices)
            for variant, selection in choices.items():
                self.assertEqual(report["profiles"][variant]["selections"], selection)
                candidate = yaml.safe_load((output / f"{variant}.yaml").read_bytes())
                self.assertEqual(candidate["proxy-groups"][0]["proxies"][0], selection["select"])

    def test_missing_variant_stops_pair_but_single_profile_update_still_works(self):
        for variant in tool.VARIANTS:
            with self.subTest(variant=variant), tempfile.TemporaryDirectory() as temp:
                folder = Path(temp)
                self.write_inputs(folder)
                (folder / f"{variant}.yaml").unlink()
                inputs = {p.name: p.read_bytes() for p in folder.iterdir()}
                with self.assertRaisesRegex(tool.ProfileError, variant):
                    tool.run(folder, Path(sys.executable), folder, require_both=True)
                self.assertEqual({p.name: p.read_bytes() for p in folder.iterdir()}, inputs)
                with patch.object(tool, "core_version", return_value="1.19.0"), patch.object(tool, "validate"):
                    output = tool.run(folder, Path(sys.executable), folder)
                report = json.loads((output / "report.json").read_text())
                self.assertEqual(set(report["profiles"]), set(tool.VARIANTS) - {variant})

    def test_input_edit_during_validation_cannot_publish(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(tool, "core_version", return_value="1.19.0"):
            folder = Path(temp)
            self.write_inputs(folder)
            def edit(*_args):
                (folder / "selections.json").write_text("{}")
            with patch.object(tool, "validate", side_effect=edit), self.assertRaises(tool.ProfileError):
                tool.run(folder, Path(sys.executable), folder)
            self.assertEqual(list(folder.glob("candidates-*")), [])

    def test_concurrent_runs_publish_distinct_complete_directories(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(tool, "core_version", return_value="1.19.0"):
            folder = Path(tmp).resolve()
            self.write_inputs(folder)
            inputs = {p: p.read_bytes() for p in folder.iterdir()}
            both_validating = Barrier(2)

            def validate(core, work, path):
                if path.name == "dns-follow.yaml":
                    both_validating.wait(timeout=5)

            with patch.object(tool, "validate", side_effect=validate), ThreadPoolExecutor(max_workers=2) as pool:
                jobs = [pool.submit(tool.run, folder, Path(sys.executable), folder, require_both=True)
                        for _ in range(2)]
                first, second = [job.result() for job in jobs]
            self.assertNotEqual(first, second)
            self.assertEqual(set(folder.glob("candidates-*")), {first, second})
            self.assertEqual(list(folder.glob(".refresh-*")), [])
            for name in ("dns-follow.yaml", "ipv4.yaml", "native-before.yaml", "report.json"):
                self.assertEqual((first / name).read_bytes(), (second / name).read_bytes())
            self.assertEqual(inputs, {p: p.read_bytes() for p in inputs})

    def test_non_mihomo_executable_fails_closed(self):
        with patch.object(tool.subprocess, "run", return_value=tool.subprocess.CompletedProcess([], 0, b"other tool 1.0")):
            with self.assertRaises(tool.ProfileError):
                tool.core_version(Path(sys.executable))

    def test_selection_json_rejects_duplicate_keys_without_echoing_content(self):
        for raw in (b'{"ipv4":{}, "ipv4":{"select":"PRIVATE-SENTINEL"}}',
                    b'{"ipv4":{"select":"one","select":"PRIVATE-SENTINEL"}}', b'{"PRIVATE-SENTINEL":'):
            with self.subTest(raw=raw), self.assertRaisesRegex(tool.ProfileError, "selections.json") as error:
                tool.json_object({"selections.json": raw}, "selections.json")
            self.assertNotIn("PRIVATE-SENTINEL", str(error.exception))

    def test_provider_boolean_integer_change_is_not_equal(self):
        for which in ("config", "group"):
            old, new = copy.deepcopy(self.base), copy.deepcopy(self.fresh)
            if which == "config":
                old["dns"], new["dns"] = {"ipv6": True}, {"ipv6": 1}
            else:
                old["proxy-groups"][0]["hidden"] = False
                new["proxy-groups"][0]["hidden"] = 0
            with self.subTest(which=which), self.assertRaises(tool.ProfileError):
                tool.check_upstream(old, new)

    def test_ordered_dns_policy_reordering_stops_update(self):
        policy = {"geosite:example": "192.0.2.53", "+.example.org": "192.0.2.54"}
        for key in ("nameserver-policy", "proxy-server-nameserver-policy"):
            old, new = copy.deepcopy(self.base), copy.deepcopy(self.fresh)
            old["dns"] = {key: policy, "enable": True}
            new["dns"] = {"enable": True, key: policy}
            tool.check_upstream(old, new)  # Order of ordinary DNS settings is immaterial.
            new["dns"][key] = dict(reversed(policy.items()))
            with self.subTest(key=key), self.assertRaisesRegex(tool.ProfileError, "DNS"):
                tool.check_upstream(old, new)

    def test_effective_dns_outbound_and_general_fallback(self):
        template = copy.deepcopy(self.template)
        base = "https://example.invalid/dns-query#"
        for fragment in ("select&DIRECT", "select&", "select%26DIRECT", "select%3Dother"):
            template["dns"]["nameserver"] = [base + fragment]
            with self.subTest(fragment=fragment), self.assertRaisesRegex(tool.ProfileError, "手动选择组"):
                tool.refresh(template, "dns-follow", {}, self.state, self.fresh)
        template["dns"]["nameserver"] = [base + "DIRECT&%73elect&h3=true"]
        template["dns"]["nameserver-policy"] = {"business.example.invalid": ["192.0.2.53"]}
        template["dns"]["fallback"] = [base + "select"]
        result = tool.refresh(template, "dns-follow", {}, self.state, self.fresh)
        self.assertEqual(result["dns"], template["dns"])
        template["dns"]["fallback"] = ["system"]
        with self.assertRaisesRegex(tool.ProfileError, "fallback"):
            tool.refresh(template, "dns-follow", {}, self.state, self.fresh)

    def test_disabled_unbound_and_circular_dns_fail(self):
        for change in ({"enable": False}, {"nameserver": ["system"]},
                       {"nameserver": ["https://example.invalid/dns-query#missing"]},
                       {"proxy-server-nameserver": self.template["dns"]["nameserver"]}):
            template = copy.deepcopy(self.template)
            template["dns"].update(change)
            with self.subTest(change=change), self.assertRaises(tool.ProfileError):
                tool.refresh(template, "dns-follow", {}, self.state, self.fresh)
        for data in (self.base, self.fresh, self.template):
            data["proxy-groups"].append({"name": "nested", "type": "select", "proxies": ["DIRECT", "one"]})
            data["proxy-groups"][0]["proxies"].append("nested")
        with self.assertRaisesRegex(tool.ProfileError, "最终未指向代理节点"):
            tool.refresh(self.template, "dns-follow", {"select": "nested"},
                         tool.check_upstream(self.base, self.fresh), self.fresh)

    def test_ipv4_guard_must_be_referenced_for_main_sites_and_keep_numeric_target(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            self.write_inputs(folder)
            valid = tool.parse_yaml((folder / "ipv4.yaml").read_bytes())
        for mutation in (
            lambda p: p["sniffer"].update({"parse-pure-ip": False}),
            lambda p: p["sniffer"]["sniff"]["TLS"].update({"override-destination": True}),
            lambda p: p["sniffer"]["sniff"]["TLS"].update({"ports": [80, "444-8443"]}),
            lambda p: p["sniffer"].pop("sniff"),
            lambda p: p["sub-rules"]["Claude-IPv4"].pop(0),
            lambda p: p["rules"].insert(0, "MATCH,DIRECT"),
            lambda p: p["rules"].insert(0, "DOMAIN-SUFFIX,anthropic.com,DIRECT"),
            lambda p: p["rules"].insert(0, "DST-PORT,443,DIRECT"),
            lambda p: p["rules"].insert(0, "IP-CIDR,0.0.0.0/0,DIRECT,no-resolve"),
            lambda p: p["rules"].insert(0, "SUB-RULE,(DST-PORT,443),Other"),
            lambda p: p["rules"].__setitem__(0, "SUB-RULE,(DOMAIN-SUFFIX,example.org),Claude-IPv4"),
        ):
            candidate = copy.deepcopy(valid)
            mutation(candidate)
            with self.subTest(mutation=mutation), self.assertRaises(tool.ProfileError):
                tool.refresh(candidate, "ipv4", {}, self.state, self.fresh)
        valid["sniffer"]["sniff"]["TLS"]["ports"] = ["440-450"]
        tool.refresh(valid, "ipv4", {}, self.state, self.fresh)
        del valid["sniffer"]["sniff"]
        valid["sniffer"].update({"sniffing": ["tls"], "port-whitelist": [443]})
        tool.refresh(valid, "ipv4", {}, self.state, self.fresh)

    def test_fixed_group_survives_pool_shrink_and_regrowth(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(tool, "core_version", return_value="1.19.0"), \
                patch.object(tool, "validate"):
            folder = Path(tmp)
            self.write_inputs(folder)
            (folder / "ipv4.yaml").unlink()
            self.template["proxy-groups"][0]["proxies"] = ["two", "one"]
            (folder / "dns-follow.yaml").write_text(yaml.safe_dump(self.template))
            smaller = copy.deepcopy(self.base)
            smaller["proxies"].pop()
            smaller["proxy-groups"][0]["proxies"].pop()
            (folder / "native-after.yaml").write_text(yaml.safe_dump(smaller))
            first = tool.run(folder, Path(sys.executable), folder)
            (first / "native-after.yaml").write_text(yaml.safe_dump(self.fresh))
            second = tool.run(first, Path(sys.executable), folder)
            new = tool.parse_yaml((second / "dns-follow.yaml").read_bytes())
            self.assertEqual(new["proxy-groups"][0]["proxies"], ["two", "one"])
            (first / "native-before.yaml").write_bytes((folder / "native-before.yaml").read_bytes())
            with self.assertRaisesRegex(tool.ProfileError, "上轮报告"):
                tool.run(first, Path(sys.executable), folder)

    def write_batch(self, root):
        for platform in tool.PLATFORMS:
            folder = root / platform
            folder.mkdir()
            self.write_inputs(folder)
            (folder / "native-after.yaml").unlink()
            for variant in tool.VARIANTS:
                p = folder / f"{variant}.yaml"
                candidate = tool.parse_yaml(p.read_bytes())
                candidate["rules"].insert(0, f"DOMAIN,{platform}.example.invalid,DIRECT")
                if platform == "android":
                    candidate["clash-for-android"] = {"append-system-dns": False}
                else:
                    candidate["tun"] = {"enable": True, "auto-route": True, "strict-route": platform == "windows"}
                p.write_text(yaml.safe_dump(candidate))
        (root / "native-after.yaml").write_text(yaml.safe_dump(self.fresh))

    def test_batch_shares_one_snapshot_and_output_is_reusable(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(tool, "core_version", return_value="1.19.0"), \
                patch.object(tool, "validate") as validate:
            root = Path(tmp)
            self.write_batch(root)
            new_source = (root / "native-after.yaml").read_bytes()
            out = tool.run(root, Path(sys.executable), root, all_platforms=True)
            self.assertEqual(validate.call_count, 6)
            self.assertEqual({p.name for p in out.iterdir()}, set(tool.PLATFORMS))
            for platform in tool.PLATFORMS:
                dest = out / platform
                self.assertFalse((root / platform / "native-after.yaml").exists())
                self.assertEqual((dest / "native-before.yaml").read_bytes(), new_source)
                report = json.loads((dest / "report.json").read_bytes())
                self.assertEqual(report["platform"], platform)
                for variant in tool.VARIANTS:
                    raw = (dest / f"{variant}.yaml").read_bytes()
                    self.assertNotIn(b"\r\n", raw)
                    self.assertEqual(report["profiles"][variant]["sha256"], hashlib.sha256(raw).hexdigest())
                    self.assertIn(f"DOMAIN,{platform}.example.invalid,DIRECT", tool.parse_yaml(raw)["rules"])
            (out / "native-after.yaml").write_bytes(new_source)
            tool.run(out, Path(sys.executable), root, all_platforms=True)
            (out / "windows" / "report.json").write_bytes((out / "mac" / "report.json").read_bytes())
            with self.assertRaisesRegex(tool.ProfileError, "平台不一致"):
                tool.run(out, Path(sys.executable), root, all_platforms=True)

    def test_batch_does_not_publish_on_last_failure_or_changed_input(self):
        for failure in ("last-core", "shared-source", "first-device", "missing-template"):
            with self.subTest(failure=failure), tempfile.TemporaryDirectory() as tmp, \
                    patch.object(tool, "core_version", return_value="1.19.0"):
                root = Path(tmp)
                self.write_batch(root)
                if failure == "missing-template":
                    (root / "android" / "ipv4.yaml").unlink()
                def fault(core, work, path):
                    if path.parent.name != "android" or path.name != "ipv4.yaml":
                        return
                    if failure == "last-core":
                        raise tool.ProfileError("test core error")
                    target = root / ("native-after.yaml" if failure == "shared-source" else "mac/ipv4.yaml")
                    target.write_bytes(target.read_bytes() + b"\n")
                with patch.object(tool, "validate", side_effect=fault), self.assertRaises(tool.ProfileError):
                    tool.run(root, Path(sys.executable), root, all_platforms=True)
                self.assertEqual(list(root.glob("candidates-*")), [])
                self.assertEqual(list(root.glob(".refresh-*")), [])

    def test_batch_rejects_swapped_templates_but_accepts_local_rule_edits(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(tool, "core_version", return_value="1.19.0"), \
                patch.object(tool, "validate"):
            root = Path(tmp)
            self.write_batch(root)
            out = tool.run(root, Path(sys.executable), root, all_platforms=True)
            (out / "native-after.yaml").write_bytes((root / "native-after.yaml").read_bytes())
            win = out / "windows" / "ipv4.yaml"
            original = tool.parse_yaml(win.read_bytes())
            win.write_bytes((out / "mac" / "ipv4.yaml").read_bytes())
            with self.assertRaisesRegex(tool.ProfileError, "另一平台"):
                tool.run(out, Path(sys.executable), root, all_platforms=True)
            original["rules"].insert(0, "DOMAIN,new-business.example.invalid,DIRECT")
            win.write_text(yaml.safe_dump(original))
            edited = tool.run(out, Path(sys.executable), root, all_platforms=True)
            self.assertEqual(tool.parse_yaml((edited / "windows" / "ipv4.yaml").read_bytes())["rules"],
                             original["rules"])

    def test_platform_settings_checked_without_touching_old_inputs(self):
        changes = (
            ("windows", "tun", {"strict-route": False}),
            ("mac", "tun", {"auto-route": False}),
            ("android", "tun", {"enable": True}),
            ("android", "clash-for-android", {"append-system-dns": True}),
        )
        for platform, key, settings in changes:
            with self.subTest(platform=platform, settings=settings), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                self.write_batch(root)
                path = root / platform / "ipv4.yaml"
                template = tool.parse_yaml(path.read_bytes())
                template.setdefault(key, {}).update(settings)
                raw = yaml.safe_dump(template).encode()
                path.write_bytes(raw)
                with self.assertRaisesRegex(tool.ProfileError, platform):
                    tool.run(root, Path(sys.executable), root, all_platforms=True)
                self.assertEqual(path.read_bytes(), raw)
                self.assertEqual(list(root.glob("candidates-*")), [])

    def test_single_device_keeps_platform_checks_and_accepts_legacy_reports(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(tool, "core_version", return_value="1.19.0"), \
                patch.object(tool, "validate"):
            root = Path(tmp)
            self.write_batch(root)
            folder = root / "windows"
            source = (root / "native-after.yaml").read_bytes()
            (folder / "native-after.yaml").write_bytes(source)
            out = tool.run(folder, Path(sys.executable), root, platform="windows")
            self.assertTrue((out / "ipv4.yaml").is_file())
            (out / "native-after.yaml").write_bytes(source)
            report = json.loads((out / "report.json").read_bytes())
            self.assertEqual(report["platform"], "windows")
            with self.assertRaisesRegex(tool.ProfileError, "平台不一致"):
                tool.run(out, Path(sys.executable), root, platform="mac")
            path = out / "ipv4.yaml"
            original = path.read_bytes()
            template = tool.parse_yaml(original)
            template["tun"]["strict-route"] = False
            path.write_bytes(yaml.safe_dump(template).encode())
            with self.assertRaisesRegex(tool.ProfileError, "strict-route"):
                tool.run(out, Path(sys.executable), root)
            path.write_bytes(original)
            for field in ("platform", "format_version"):
                del report[field]
            for record in report["profiles"].values():
                del record["fixed_groups"]
            (out / "report.json").write_bytes(json.dumps(report).encode())
            tool.run(out, Path(sys.executable), root, platform="windows")

    def test_partial_or_unreadable_history_cannot_drop_fixed_groups(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(tool, "core_version", return_value="1.19.0"), \
                patch.object(tool, "validate"):
            root = Path(tmp)
            self.write_batch(root)
            out = tool.run(root, Path(sys.executable), root, all_platforms=True)
            (out / "native-after.yaml").write_bytes((root / "native-after.yaml").read_bytes())
            path = out / "android" / "report.json"
            original = json.loads(path.read_bytes())
            for mutation in (lambda r: r.clear(), lambda r: r.pop("inputs_sha256"),
                             lambda r: r.update(format_version=999), lambda r: r["profiles"].pop("ipv4"),
                             lambda r: r["profiles"].update(ipv4=None),
                             lambda r: r["profiles"]["ipv4"].pop("fixed_groups")):
                damaged = copy.deepcopy(original)
                mutation(damaged)
                path.write_bytes(json.dumps(damaged).encode())
                with self.subTest(mutation=mutation), self.assertRaisesRegex(tool.ProfileError, "android/report.json"):
                    tool.run(out, Path(sys.executable), root, all_platforms=True)
                self.assertEqual(list(out.glob("candidates-*")), [])

    def test_cli_all_platforms_and_core_timeout(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.write_batch(root)
            argv = ["refresh_profiles.py", str(root), "--core", sys.executable, "--geo-dir", tmp, "--all-platforms"]
            # main() sets a process-wide umask; restore it after the test.
            mask = tool.os.umask(0o077)
            try:
                with patch.object(sys, "argv", argv), patch.object(tool, "core_version", return_value="1.19.0"), \
                        patch.object(tool, "validate") as validate, redirect_stdout(io.StringIO()):
                    self.assertEqual(tool.main(), 0)
                    self.assertEqual(validate.call_count, 6)
            finally:
                tool.os.umask(mask)
            timeout = tool.subprocess.TimeoutExpired(["mihomo"], 90)
            with patch.object(tool.subprocess, "run", side_effect=timeout), \
                    self.assertRaisesRegex(tool.ProfileError, "android/ipv4.yaml.*超时"):
                tool.validate(Path(sys.executable), root, root / "android" / "ipv4.yaml")
