import copy
import importlib.util
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import yaml

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("manual_profile", ROOT / "scripts/build_manual_profile.py")
manual = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(manual)


class ManualProfileTests(unittest.TestCase):
    def setUp(self):
        self.source = {
            "proxies": [{"name": "sample-node", "type": "ss", "server": "example.invalid",
                         "port": 443, "cipher": "aes-128-gcm", "password": "synthetic-only"}],
            "proxy-groups": [{"name": "手动代理", "type": "select", "proxies": ["sample-node"]}],
            "rules": ["DOMAIN,example.org,DIRECT", "DOMAIN,example.org,DIRECT", "MATCH,手动代理"],
            "dns": {"fake-ip-filter": ["+.lan"], "nameserver-policy": {"example.org": "223.5.5.5"},
                    "fallback": ["https://example.invalid/dns-query"]},
            "tun": {"stack": "mixed", "route-exclude-address": ["10.0.0.0/8"], "dns-hijack": ["tcp://any:53"]},
            "custom-source-key": {"keep": True},
        }
        self.overlay = manual.read_yaml(ROOT / "templates/profile-overlay.example.yaml")

    def test_preserves_source_rules_credentials_groups_and_unmentioned_fields(self):
        original = copy.deepcopy(self.source)
        fragment = copy.deepcopy(self.overlay)
        result = manual.build(self.source, self.overlay, "手动代理")
        self.assertEqual(self.source, original)
        self.assertEqual(self.overlay, fragment)
        for key in ("proxies", "proxy-groups", "custom-source-key"):
            self.assertEqual(result[key], original[key])
        self.assertEqual(result["rules"][len(self.overlay["rules"]):], original["rules"])
        self.assertEqual(result["dns"]["nameserver-policy"], original["dns"]["nameserver-policy"])
        self.assertEqual(result["dns"]["fallback"], original["dns"]["fallback"])
        self.assertEqual(result["tun"]["stack"], "mixed")
        self.assertEqual(result["tun"]["route-exclude-address"], ["10.0.0.0/8"])

    def test_expected_targets_dns_and_additive_lists(self):
        self.overlay["dns"]["fake-ip-filter"] = ["+.lan", "+.local"]
        result = manual.build(self.source, self.overlay, "手动代理")
        self.assertEqual(result["dns"]["nameserver"], ["https://1.1.1.1/dns-query#手动代理"])
        self.assertEqual(result["dns"]["fake-ip-filter"], ["+.lan", "+.local"])
        self.assertEqual(result["tun"]["dns-hijack"], ["tcp://any:53", "any:53"])
        self.assertFalse(result["ipv6"])
        self.assertFalse(result["dns"]["ipv6"])
        for domain in ("claude.ai", "anthropic.com", "claudeusercontent.com", "claude.com",
                       "challenges.cloudflare.com", "dnstest.dev"):
            self.assertIn(f"DOMAIN-SUFFIX,{domain},手动代理", result["rules"][:6])

    def test_rejects_missing_automatic_ambiguous_or_unsafe_selector(self):
        for selector in ("choice&DIRECT", "choice=one"):
            source = copy.deepcopy(self.source)
            source["proxy-groups"][0]["name"] = selector
            with self.subTest(selector=selector), self.assertRaisesRegex(manual.ProfileError, "组不能为空或含"):
                manual.build(source, self.overlay, selector)
        for selector in ("", "missing", "a,b", "a#b", "a\nb"):
            with self.subTest(selector=selector), self.assertRaises(manual.ProfileError):
                manual.build(self.source, self.overlay, selector)
        self.source["proxy-groups"][0]["type"] = "url-test"
        with self.assertRaises(manual.ProfileError):
            manual.build(self.source, self.overlay, "手动代理")
        self.source["proxy-groups"][0]["type"] = "select"
        self.source["proxy-groups"] *= 2
        with self.assertRaises(manual.ProfileError):
            manual.build(self.source, self.overlay, "手动代理")

    def test_rejects_partial_subscription_and_wrong_rule_type(self):
        for key, value in (("proxies", []), ("rules", "MATCH,DIRECT"), ("rules", [])):
            source = copy.deepcopy(self.source)
            source[key] = value
            with self.subTest(key=key, value=value), self.assertRaises(manual.ProfileError):
                manual.build(source, self.overlay, "手动代理")

    def test_accepts_provider_source_without_rewriting_provider(self):
        del self.source["proxies"]
        self.source["proxy-providers"] = {"pool": {"type": "file", "path": "nodes.yaml"}}
        self.source["proxy-groups"][0] = {"name": "手动代理", "type": "select", "use": ["pool"]}
        result = manual.build(self.source, self.overlay, "手动代理")
        self.assertEqual(result["proxy-providers"], self.source["proxy-providers"])

    def test_fragment_cannot_replace_nodes(self):
        self.overlay["proxies"] = []
        with self.assertRaises(manual.ProfileError):
            manual.build(self.source, self.overlay, "手动代理")

    def test_rejects_duplicate_keys_merge_keys_and_nonmapping(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "input.yaml"
            for data in ("dns: {}\ndns: {}\n", "a: &base {x: 1}\nb: {<<: *base}\n", "- not-a-profile\n"):
                path.write_text(data)
                with self.subTest(data=data), self.assertRaises(manual.ProfileError):
                    manual.read_yaml(path)

    def test_wrong_dns_shape_fails_without_erasing_source(self):
        self.source["dns"] = ["unexpected"]
        with self.assertRaises(manual.ProfileError):
            manual.build(self.source, self.overlay, "手动代理")

    def test_ambiguous_credentials_never_change_during_serialization(self):
        for literal in ("001234", "on", "2026-12-02"):
            with self.subTest(literal=literal), self.assertRaisesRegex(manual.ProfileError, "凭据") as error:
                manual.parse_yaml(f"proxies: [{{password: {literal}}}]")
            self.assertNotIn(literal, str(error.exception))
            source = manual.parse_yaml(f"proxies: [{{password: '{literal}'}}]")
            self.assertEqual(manual.parse_yaml(yaml.safe_dump(source))["proxies"][0]["password"], literal)

    def test_android_requires_independent_vpn_setup(self):
        result = manual.build(self.source, self.overlay, "手动代理", "android")
        self.assertNotIn("tun", result)
        self.assertFalse(result["clash-for-android"]["append-system-dns"])
        self.assertFalse(result["ipv6"])

    def test_windows_ipv4(self):
        self.source["external-controller-unix"] = "local-test"
        self.source["secret"] = "test-only"
        result = manual.build(self.source, self.overlay, "手动代理", "windows", "ipv4")
        self.assertNotIn("secret", result)
        self.assertNotIn("external-controller-unix", result)
        self.assertTrue(result["tun"]["strict-route"])
        self.assertEqual(result["dns"]["enhanced-mode"], "normal")
        self.assertEqual(result["sub-rules"]["Claude-IPv4"], ["IP-CIDR,0.0.0.0/0,手动代理,no-resolve", "MATCH,REJECT"])
        self.assertFalse(result["sniffer"]["sniff"]["TLS"]["override-destination"])

    def test_refuses_overwrite_and_symlink_and_uses_private_permissions(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "candidate.yaml"
            manual.write_new(path, {"mode": "rule"})
            if os.name != "nt":
                self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
            before = path.read_bytes()
            with self.assertRaises(manual.ProfileError):
                manual.write_new(path, {"mode": "direct"})
            self.assertEqual(path.read_bytes(), before)
            if os.name == "nt":
                return  # Creating symlinks can require Developer Mode on Windows.
            link = Path(directory) / "link.yaml"
            os.symlink(path, link)
            with self.assertRaises(manual.ProfileError):
                manual.write_new(link, {"mode": "direct"})
            self.assertEqual(path.read_bytes(), before)

    def test_cli_does_not_echo_private_yaml_on_parse_error(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.yaml"
            output = Path(directory) / "candidate.yaml"
            for raw in ("password: [SYNTHETIC_SECRET\n", "password: !!int SYNTHETIC_SECRET\n"):
                path.write_text(raw, encoding="utf-8")
                with self.subTest(raw=raw):
                    process = subprocess.run([sys.executable, str(ROOT / "scripts/build_manual_profile.py"),
                                              "--source", str(path), "--overlay", str(path),
                                              "--selector", "手动代理", "--output", str(output)],
                                             capture_output=True, text=True)
                    self.assertNotEqual(process.returncode, 0)
                    self.assertNotIn("SYNTHETIC_SECRET", process.stdout + process.stderr)
                    self.assertNotIn("Traceback", process.stderr)
                    self.assertFalse(output.exists())

    def test_failed_write_does_not_publish_partial_candidate(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "candidate.yaml"
            with patch.object(manual.os, "fsync", side_effect=OSError("simulated disk failure")):
                with self.assertRaises(OSError):
                    manual.write_new(path, {"mode": "rule"})
            self.assertFalse(path.exists())
            self.assertEqual(list(Path(directory).iterdir()), [])

    def test_cli_synthetic_round_trip_does_not_modify_inputs(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "source.yaml"
            output = Path(directory) / "candidate.yaml"
            manual.write_new(source, self.source)
            before = source.read_bytes()
            process = subprocess.run([sys.executable, str(ROOT / "scripts/build_manual_profile.py"),
                                      "--source", str(source), "--overlay", str(ROOT / "templates/profile-overlay.example.yaml"),
                                      "--selector", "手动代理", "--output", str(output)],
                                     capture_output=True, text=True)
            self.assertEqual(process.returncode, 0, process.stderr)
            self.assertEqual(source.read_bytes(), before)
            self.assertEqual(manual.read_yaml(output)["rules"][6:], self.source["rules"])
            self.assertNotIn("synthetic-only", process.stdout + process.stderr)


if __name__ == "__main__":
    unittest.main()
