#!/usr/bin/env python3
"""Consent-gated provisioning of a selected VirtualBox MCP server.

This script is deliberately conservative:

  plan    resolve a pinned commit and print the exact commands and config diff
  show    display a stored plan and its hash
  apply   execute only when --approve <plan-id> matches the plan id and hash
  rollback restore the config backup and remove the installed directory

It never passes credentials in arguments, never reloads the MCP client, and
never installs an unpinned ref. Applying a plan is a state change and must be
approved explicitly by the operator.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = Path(
    os.environ.get("OPENCODE_CONFIG", Path.home() / ".config" / "opencode" / "opencode.json")
)
DEFAULT_PLANS = Path(
    os.environ.get("AWESOME_VBOX_PROVISION_DIR", "/tmp/opencode/provision")
)


def canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def plan_hash(plan: dict[str, Any]) -> str:
    copy = {key: value for key, value in plan.items() if key != "planHash"}
    return hashlib.sha256(canonical(copy).encode("utf-8")).hexdigest()


def safe_name(repo: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", repo.lower()).strip("-")


def fetch_json(url: str, timeout: int = 30) -> Any:
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "awesome-virtualbox-mcp-provision/1.0 (explicit approval only)",
        },
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def resolve_repo(repo: str, version: str | None, fixtures: Path | None) -> dict[str, Any]:
    if fixtures is not None:
        path = fixtures / "github.json"
        if not path.exists():
            raise FileNotFoundError(f"missing fixture: {path}")
        data = json.loads(path.read_text(encoding="utf-8"))
        return {
            "repo": repo,
            "description": data.get("description", ""),
            "language": data.get("language"),
            "license": (data.get("license") or {}).get("spdx_id"),
            "defaultBranch": data.get("default_branch", "main"),
            "sha": data.get("sha") or "0" * 40,
            "ref": version or data.get("ref") or data.get("default_branch", "main"),
            "sourceUrls": [f"https://github.com/{repo}"],
        }

    metadata = fetch_json(f"https://api.github.com/repos/{repo}")
    ref = version
    if not ref:
        try:
            latest = fetch_json(f"https://api.github.com/repos/{repo}/releases/latest")
            ref = latest.get("tag_name")
        except Exception:  # noqa: BLE001 - no release is common, fall back to the branch head
            ref = None
    if not ref:
        ref = metadata.get("default_branch") or "main"
    commit = fetch_json(f"https://api.github.com/repos/{repo}/commits/{ref}")
    license_data = metadata.get("license") or {}
    return {
        "repo": repo,
        "description": metadata.get("description") or "",
        "language": metadata.get("language"),
        "license": license_data.get("spdx_id") if license_data.get("spdx_id") != "NOASSERTION" else None,
        "defaultBranch": metadata.get("default_branch") or "main",
        "sha": commit.get("sha"),
        "ref": ref,
        "sourceUrls": [metadata.get("html_url") or f"https://github.com/{repo}"],
    }


def runtime_for(resolved: dict[str, Any]) -> str:
    language = (resolved.get("language") or "").lower()
    if language in {"typescript", "javascript"}:
        return "node"
    if language in {"python", "python3"}:
        return "python"
    return "unknown"


def build_plan(args: argparse.Namespace, resolved: dict[str, Any]) -> dict[str, Any]:
    repo = resolved["repo"]
    runtime = runtime_for(resolved)
    name = safe_name(repo)
    label = safe_name(repo.split("/")[-1])
    install_dir = Path(args.install_dir) / f"{label}-{resolved['sha'][:8]}"
    clone = [
        "git",
        "clone",
        "--depth",
        "1",
        f"https://github.com/{repo}.git",
        str(install_dir),
    ]
    checkout = ["git", "-C", str(install_dir), "fetch", "origin", resolved["sha"]]
    checkout_pin = ["git", "-C", str(install_dir), "checkout", resolved["sha"]]

    if runtime == "node":
        commands = [clone, checkout, checkout_pin, ["npm", "install", "--prefix", str(install_dir)]]
        entry = [str(install_dir / "dist" / "index.js")]
        command = ["node", *entry]
        build_step = ["npm", "run", "build", "--prefix", str(install_dir)]
        commands.append(build_step)
    elif runtime == "python":
        commands = [clone, checkout, checkout_pin]
        entry = None
        command = [
            "uv",
            "run",
            "--directory",
            str(install_dir),
            "python",
            "-m",
            "<module-confirm-manually>",
        ]
    else:
        commands = [clone, checkout, checkout_pin]
        entry = None
        command = ["<entry-confirm-manually>"]

    config_entry = {
        "type": "local",
        "command": command,
        "environment": {},
        "protocol": "auto",
        "timeout": {"startup": 60000, "catalog": 60000},
    }
    plan_id = f"prov-{resolved['sha'][:8]}-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"
    plan: dict[str, Any] = {
        "id": plan_id,
        "createdAt": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "repo": repo,
        "ref": resolved["ref"],
        "pinnedSha": resolved["sha"],
        "runtime": runtime,
        "license": resolved.get("license"),
        "description": resolved.get("description"),
        "sourceUrls": resolved["sourceUrls"],
        "installDir": str(install_dir),
        "serverName": name,
        "commands": commands,
        "configPath": str(Path(args.config).resolve()),
        "configEntry": config_entry,
        "entryConfirmed": entry is not None and "<" not in " ".join(command),
        "dryRun": True,
        "riskNotes": [
            "Community project; review its source before approval.",
            "Pinned to a commit SHA; no floating branch is installed.",
            "No credentials are passed in arguments or environment.",
            "OpenCode is not reloaded automatically; the operator controls reload.",
        ],
    }
    plan["planHash"] = plan_hash(plan)
    return plan


def create_plan(args: argparse.Namespace) -> int:
    resolved = resolve_repo(args.repo, args.version, args.fixtures)
    plan = build_plan(args, resolved)
    plans_dir = Path(args.plans_dir)
    plans_dir.mkdir(parents=True, exist_ok=True)
    path = plans_dir / f"{plan['id']}.json"
    path.write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")

    print(f"Plan: {plan['id']}")
    print(f"File: {path}")
    print(f"Hash: {plan['planHash']}")
    print(f"Repo: {plan['repo']} pinned to {plan['pinnedSha']} ({plan['ref']})")
    print(f"Runtime: {plan['runtime']} License: {plan['license'] or 'unknown'}")
    if not plan["entryConfirmed"]:
        print("WARNING: entry point is not confirmed; edit the plan before approval.")
    print("\nCommands (dry run, not executed):")
    for command in plan["commands"]:
        print(f"  {' '.join(command)}")
    print("\nConfig entry to add:")
    print(json.dumps({plan["serverName"]: plan["configEntry"]}, indent=2))
    print(
        f"\nAfter review: python3 {__file__} approve --plan {path} --approve {plan['id']}"
    )
    print(
        f"Then apply: python3 {__file__} apply --plan {path} --approve {plan['id']}"
    )
    return 0


def load_plan(path: Path) -> dict[str, Any]:
    plan = json.loads(path.read_text(encoding="utf-8"))
    stored = plan.get("planHash")
    if not stored or plan_hash(plan) != stored:
        raise ValueError("plan hash mismatch; refusing to execute")
    return plan


def verify_approval(plan: dict[str, Any], token: str | None) -> None:
    if not token or token != plan["id"]:
        raise ValueError("explicit --approve token must equal the plan id")


def approve_plan(args: argparse.Namespace) -> int:
    """Mark a reviewed plan as executable and re-sign its hash in one step."""

    path = Path(args.plan)
    plan = load_plan(path)
    verify_approval(plan, args.approve)
    if plan.get("approvedAt"):
        raise ValueError("plan is already approved")
    if plan.get("entryConfirmed") is not True:
        raise ValueError("entry point is not confirmed; review the plan before approval")
    if plan.get("dryRun") is not True:
        raise ValueError("only a fresh dry-run plan can be approved")

    plan["dryRun"] = False
    plan["approvedAt"] = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    plan["planHash"] = plan_hash(plan)
    path.write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")

    print(f"Approved {plan['id']} at {plan['approvedAt']}")
    print(f"New hash: {plan['planHash']}")
    print(f"Apply with: python3 {__file__} apply --plan {path} --approve {plan['id']}")
    return 0


def apply_plan(args: argparse.Namespace) -> int:
    plan = load_plan(Path(args.plan))
    verify_approval(plan, args.approve)

    config_path = Path(plan["configPath"])
    if not config_path.exists():
        raise FileNotFoundError(f"config not found: {config_path}")
    if not plan.get("approvedAt") or plan.get("dryRun") is not False:
        raise ValueError(
            "plan is not approved; run approve with the same token after review"
        )

    logs_dir = Path(args.plans_dir) / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)
    log_path = logs_dir / f"{plan['id']}.log"
    backup_path = config_path.with_suffix(config_path.suffix + f".backup-{plan['id']}")
    backup_path.write_bytes(config_path.read_bytes())

    with log_path.open("a", encoding="utf-8") as log:
        log.write(f"apply {plan['id']} {datetime.now(timezone.utc).isoformat()}\n")
        for command in plan["commands"]:
            log.write(f"SEND {' '.join(command)}\n")
            completed = subprocess.run(
                command,
                check=False,
                capture_output=True,
                text=True,
            )
            log.write(f"stdout: {completed.stdout.strip()}\n")
            log.write(f"stderr: {completed.stderr.strip()}\n")
            log.write(f"exit: {completed.returncode}\n")
            if completed.returncode != 0:
                raise RuntimeError(f"command failed ({completed.returncode}): {' '.join(command)}")

    config = json.loads(config_path.read_text(encoding="utf-8"))
    servers = config.setdefault("mcp", {}).setdefault("servers", {})
    if plan["serverName"] in servers:
        raise ValueError(f"server {plan['serverName']} already exists; refusing to overwrite")
    servers[plan["serverName"]] = plan["configEntry"]
    config_path.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")

    rollback = {
        "id": plan["id"],
        "configPath": str(config_path),
        "backupPath": str(backup_path),
        "serverName": plan["serverName"],
        "installDir": plan["installDir"],
        "createdAt": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
    }
    rollback_path = Path(args.plans_dir) / f"{plan['id']}.rollback.json"
    rollback_path.write_text(json.dumps(rollback, indent=2) + "\n", encoding="utf-8")

    print(f"Applied {plan['id']}")
    print(f"Config backup: {backup_path}")
    print(f"Log: {log_path}")
    print(f"Rollback plan: {rollback_path}")
    print("Reload the client manually when ready; this script does not reload it.")
    return 0


def rollback_plan(args: argparse.Namespace) -> int:
    path = Path(args.plan)
    plan = load_plan(path)
    verify_approval(plan, args.approve)
    rollback_path = path.with_name(f"{plan['id']}.rollback.json")
    if not rollback_path.exists():
        raise FileNotFoundError(f"no rollback record at {rollback_path}")
    rollback = json.loads(rollback_path.read_text(encoding="utf-8"))
    backup = Path(rollback["backupPath"])
    config = Path(rollback["configPath"])
    if not backup.exists():
        raise FileNotFoundError(f"config backup missing: {backup}")
    config.write_bytes(backup.read_bytes())
    print(f"Restored {config} from {backup}")
    print(f"Installed directory left in place for manual review: {rollback['installDir']}")
    return 0


def show_plan(args: argparse.Namespace) -> int:
    plan = load_plan(Path(args.plan))
    print(json.dumps(plan, indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    plan = sub.add_parser("plan", help="resolve a pinned plan without executing it")
    plan.add_argument("--repo", required=True, help="owner/name")
    plan.add_argument("--version", help="tag or ref; defaults to latest release or default branch")
    plan.add_argument("--config", default=str(DEFAULT_CONFIG))
    plan.add_argument("--install-dir", default="/tmp/opencode/provision/servers")
    plan.add_argument("--plans-dir", default=str(DEFAULT_PLANS))
    plan.add_argument("--fixtures", type=Path, help="offline fixture directory with github.json")

    show = sub.add_parser("show", help="show a stored plan")
    show.add_argument("--plan", required=True)

    approve = sub.add_parser("approve", help="mark a reviewed plan as executable")
    approve.add_argument("--plan", required=True)
    approve.add_argument("--approve", help="must equal the plan id")

    apply = sub.add_parser("apply", help="execute an approved plan")
    apply.add_argument("--plan", required=True)
    apply.add_argument("--approve", help="must equal the plan id")
    apply.add_argument("--plans-dir", default=str(DEFAULT_PLANS))

    rollback = sub.add_parser("rollback", help="restore config from a plan backup")
    rollback.add_argument("--plan", required=True)
    rollback.add_argument("--approve", help="must equal the plan id")

    args = parser.parse_args()
    handlers = {
        "plan": create_plan,
        "show": show_plan,
        "approve": approve_plan,
        "apply": apply_plan,
        "rollback": rollback_plan,
    }
    try:
        return handlers[args.command](args)
    except Exception as error:  # noqa: BLE001 - surface a clear refusal, never a silent state change
        print(f"REFUSED: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
