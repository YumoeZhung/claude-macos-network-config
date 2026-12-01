import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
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
                             dns={"enhanced-mode": "fake-ip", "ipv6": False},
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

    def write_inputs(self, folder):
        ipv4 = copy.deepcopy(self.template)
        ipv4["dns"]["enhanced-mode"] = "normal"
        ipv4["sniffer"] = {"enable": True}
        ipv4["sub-rules"] = {"Claude-IPv4": ["MATCH,REJECT"]}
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

    def test_non_mihomo_executable_fails_closed(self):
        with patch.object(tool.subprocess, "run", return_value=tool.subprocess.CompletedProcess([], 0, b"other tool 1.0")):
            with self.assertRaises(tool.ProfileError):
                tool.core_version(Path(sys.executable))
