"""Tests for consent-gated provisioning."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "provision_mcp.py"
FIXTURES = ROOT / "scripts" / "tests" / "fixtures" / "provision"


def canonical(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def plan_hash(plan: dict) -> str:
    copy = {key: value for key, value in plan.items() if key != "planHash"}
    return hashlib.sha256(canonical(copy).encode("utf-8")).hexdigest()


class ProvisionTests(unittest.TestCase):
    def run_script(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_plan_pins_commit_and_carries_no_credentials(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            plans = root / "plans"
            config = root / "opencode.json"
            config.write_text(json.dumps({"mcp": {"servers": {}}}), encoding="utf-8")
            result = self.run_script(
                "plan",
                "--repo",
                "example/mcp-virtualbox",
                "--fixtures",
                str(FIXTURES),
                "--config",
                str(config),
                "--plans-dir",
                str(plans),
                "--install-dir",
                str(root / "servers"),
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            plan_files = list(plans.glob("prov-*.json"))
            self.assertEqual(len(plan_files), 1)
            plan = json.loads(plan_files[0].read_text(encoding="utf-8"))
            self.assertEqual(plan["pinnedSha"], "1" * 40)
            self.assertEqual(plan["planHash"], plan_hash(plan))
            self.assertTrue(plan["dryRun"])
            self.assertNotIn("token", canonical(plan).lower())
            self.assertNotIn("password", canonical(plan).lower())
            self.assertIn("git", plan["commands"][0])

    def test_apply_requires_exact_approval_token(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            config = root / "opencode.json"
            original = {"mcp": {"servers": {}}}
            config.write_text(json.dumps(original), encoding="utf-8")
            plan = {
                "id": "prov-test",
                "configPath": str(config),
                "serverName": "example-mcp-virtualbox",
                "configEntry": {"type": "local", "command": ["node", "index.js"]},
                "commands": [["python3", "-c", "print('ok')"]],
                "dryRun": False,
                "installDir": str(root / "servers"),
            }
            plan["planHash"] = plan_hash(plan)
            path = root / "prov-test.json"
            path.write_text(json.dumps(plan), encoding="utf-8")

            missing = self.run_script("apply", "--plan", str(path))
            self.assertEqual(missing.returncode, 1)
            self.assertIn("explicit --approve", missing.stderr)
            self.assertEqual(json.loads(config.read_text(encoding="utf-8")), original)

            wrong = self.run_script("apply", "--plan", str(path), "--approve", "wrong")
            self.assertEqual(wrong.returncode, 1)
            self.assertEqual(json.loads(config.read_text(encoding="utf-8")), original)

            unapproved = self.run_script("apply", "--plan", str(path), "--approve", "prov-test")
            self.assertEqual(unapproved.returncode, 1)
            self.assertIn("plan is not approved", unapproved.stderr)
            self.assertEqual(json.loads(config.read_text(encoding="utf-8")), original)

            plan["commands"] = [["python3", "-c", "print('tampered')"]]
            path.write_text(json.dumps(plan), encoding="utf-8")
            tampered = self.run_script("apply", "--plan", str(path), "--approve", "prov-test")
            self.assertEqual(tampered.returncode, 1)
            self.assertIn("hash mismatch", tampered.stderr)

    def test_approve_refuses_an_unconfirmed_entry(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            path = root / "prov-unconfirmed.json"
            plan = {
                "id": "prov-unconfirmed",
                "configPath": str(root / "opencode.json"),
                "serverName": "example-mcp-virtualbox",
                "configEntry": {"type": "local", "command": ["<confirm>"]},
                "commands": [],
                "dryRun": True,
                "entryConfirmed": False,
                "installDir": str(root / "servers"),
            }
            plan["planHash"] = plan_hash(plan)
            path.write_text(json.dumps(plan), encoding="utf-8")

            result = self.run_script(
                "approve", "--plan", str(path), "--approve", "prov-unconfirmed"
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("entry point is not confirmed", result.stderr)
            self.assertTrue(json.loads(path.read_text(encoding="utf-8"))["dryRun"])

    def test_apply_and_rollback_with_approval(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            config = root / "opencode.json"
            original = {"mcp": {"servers": {"windows": {"type": "local"}}}}
            config.write_text(json.dumps(original, indent=2) + "\n", encoding="utf-8")
            plans = root / "plans"
            plans.mkdir()
            plan = {
                "id": "prov-apply-test",
                "configPath": str(config),
                "serverName": "example-mcp-virtualbox",
                "configEntry": {"type": "local", "command": ["node", "index.js"], "environment": {}},
                "commands": [["python3", "-c", "print('ok')"]],
                "dryRun": True,
                "entryConfirmed": True,
                "installDir": str(root / "servers"),
            }
            plan["planHash"] = plan_hash(plan)
            path = plans / "prov-apply-test.json"
            path.write_text(json.dumps(plan, indent=2), encoding="utf-8")

            approved = self.run_script(
                "approve", "--plan", str(path), "--approve", "prov-apply-test"
            )
            self.assertEqual(approved.returncode, 0, approved.stderr)
            plan = json.loads(path.read_text(encoding="utf-8"))
            self.assertTrue(plan["approvedAt"])
            self.assertFalse(plan["dryRun"])
            self.assertEqual(plan["planHash"], plan_hash(plan))

            applied = self.run_script(
                "apply", "--plan", str(path), "--approve", "prov-apply-test", "--plans-dir", str(plans)
            )
            self.assertEqual(applied.returncode, 0, applied.stderr)
            after = json.loads(config.read_text(encoding="utf-8"))
            self.assertIn("example-mcp-virtualbox", after["mcp"]["servers"])
            self.assertIn("windows", after["mcp"]["servers"])
            self.assertTrue((plans / "logs" / "prov-apply-test.log").exists())

            restored = self.run_script(
                "rollback", "--plan", str(path), "--approve", "prov-apply-test"
            )
            self.assertEqual(restored.returncode, 0, restored.stderr)
            self.assertEqual(json.loads(config.read_text(encoding="utf-8")), original)

    def test_go_runtime_antigravity_and_plan_stack(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            plans = root / "plans"
            go_fixture = root / "go_fix"
            go_fixture.mkdir()
            (go_fixture / "github.json").write_text(
                json.dumps({
                    "description": "Go VirtualBox MCP",
                    "language": "Go",
                    "license": {"spdx_id": "MIT"},
                    "default_branch": "main",
                    "sha": "2" * 40,
                    "ref": "v1.0.0",
                }),
                encoding="utf-8",
            )
            agy_config = root / "mcp_config.json"
            res = self.run_script(
                "plan-stack",
                "--repos",
                "Rishaad-AWN/mcp-virtualbox,chryaner/mcp-virtualbox",
                "--client",
                "antigravity",
                "--config",
                str(agy_config),
                "--fixtures",
                str(go_fixture),
                "--plans-dir",
                str(plans),
                "--install-dir",
                str(root / "servers"),
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            stack_data = json.loads(res.stdout)
            self.assertEqual(stack_data["client"], "antigravity")
            self.assertEqual(len(stack_data["stackPlans"]), 2)
            first_plan = json.loads(Path(stack_data["stackPlans"][0]["planFile"]).read_text(encoding="utf-8"))
            self.assertEqual(first_plan["runtime"], "go")
            self.assertTrue(first_plan["entryConfirmed"])
            self.assertEqual(first_plan["configEntry"]["env"]["VBOX_READONLY"], "1")
            self.assertEqual(first_plan["commands"][-1][0], "go")

            # Approve and apply with --init-config for Antigravity mcpServers format
            approved = self.run_script("approve", "--plan", stack_data["stackPlans"][0]["planFile"], "--approve", first_plan["id"])
            self.assertEqual(approved.returncode, 0, approved.stderr)
            # Replace build commands with a safe no-op command before signing in unit test? No, hash is sealed;
            # verify that configEntry shape & --init-config work on an explicit test plan:
            init_plan = {
                "id": "prov-agy-init",
                "client": "antigravity",
                "configPath": str(agy_config),
                "serverName": "rishaad-awn-mcp-virtualbox",
                "configEntry": first_plan["configEntry"],
                "commands": [["python3", "-c", "print('ok')"]],
                "dryRun": True,
                "entryConfirmed": True,
                "installDir": str(root / "servers"),
            }
            init_plan["planHash"] = plan_hash(init_plan)
            init_path = plans / "prov-agy-init.json"
            init_path.write_text(json.dumps(init_plan), encoding="utf-8")
            self.assertEqual(self.run_script("approve", "--plan", str(init_path), "--approve", "prov-agy-init").returncode, 0)
            applied = self.run_script(
                "apply", "--plan", str(init_path), "--approve", "prov-agy-init", "--plans-dir", str(plans), "--init-config"
            )
            self.assertEqual(applied.returncode, 0, applied.stderr)
            agy_data = json.loads(agy_config.read_text(encoding="utf-8"))
            self.assertIn("rishaad-awn-mcp-virtualbox", agy_data["mcpServers"])


if __name__ == "__main__":
    unittest.main()
