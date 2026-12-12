#!/usr/bin/env python3
"""Consent-gated provisioning of selected VirtualBox MCP servers.

This script is deliberately conservative:

  plan        resolve a pinned commit and print the exact commands and config diff
  plan-stack  resolve pinned plans for a multi-repo stack in one pass
  show        display a stored plan and its hash
  approve     mark a reviewed plan as executable and re-sign its hash
  apply       execute only when --approve <plan-id> matches the plan id and hash
  rollback    restore the config backup and leave the installed dir for review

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
import shlex
import subprocess
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
CURATED_INDEX = ROOT / "data" / "servers.json"
DEFAULT_CONFIG = Path(
    os.environ.get("OPENCODE_CONFIG", Path.home() / ".config" / "opencode" / "opencode.json")
)
DEFAULT_PLANS = Path(
    os.environ.get("AWESOME_VBOX_PROVISION_DIR", "/tmp/opencode/provision")
)

CLIENT_CONFIG_DEFAULTS: dict[str, Path] = {
    "opencode": Path.home() / ".config" / "opencode" / "opencode.json",
    "antigravity": Path.home() / ".gemini" / "config" / "mcp_config.json",
    "claude-code": Path.home() / ".claude.json",
    "claude-desktop": Path.home() / ".config" / "Claude" / "claude_desktop_config.json",
    "cursor": Path.home() / ".cursor" / "mcp.json",
    "vscode": Path(".vscode") / "mcp.json",
    "gemini-cli": Path.home() / ".gemini" / "settings.json",
    "pi": Path.home() / ".pi" / "agent" / "mcp.json",
}

SUPPORTED_CLIENTS = tuple(CLIENT_CONFIG_DEFAULTS.keys())


def canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def plan_hash(plan: dict[str, Any]) -> str:
    copy = {key: value for key, value in plan.items() if key != "planHash"}
    return hashlib.sha256(canonical(copy).encode("utf-8")).hexdigest()


def safe_name(repo: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", repo.lower()).strip("-")


def lookup_curated(repo: str) -> dict[str, Any] | None:
    if not CURATED_INDEX.exists():
        return None
    try:
        data = json.loads(CURATED_INDEX.read_text(encoding="utf-8"))
        target = repo.lower()
        for server in data.get("servers", []):
            if str(server.get("repo", "")).lower() == target or str(server.get("id", "")).lower() == target:
                return server
    except Exception:  # noqa: BLE001 - curated lookup is advisory
        return None
    return None


def fetch_json(url: str, timeout: int = 30) -> Any:
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "awesome-virtualbox-mcp-provision/1.1 (explicit approval only)",
        },
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def resolve_repo(repo: str, version: str | None, fixtures: Path | None) -> dict[str, Any]:
    curated = lookup_curated(repo)
    resolved_repo = curated["repo"] if curated else repo

    if fixtures is not None:
        path = fixtures / "github.json"
        if not path.exists():
            raise FileNotFoundError(f"missing fixture: {path}")
        data = json.loads(path.read_text(encoding="utf-8"))
        return {
            "repo": resolved_repo,
            "description": data.get("description") or (curated or {}).get("description", ""),
            "language": data.get("language") or (curated or {}).get("language"),
            "license": (data.get("license") or {}).get("spdx_id") or (curated or {}).get("license"),
            "defaultBranch": data.get("default_branch", "main"),
            "sha": data.get("sha") or "0" * 40,
            "ref": version or data.get("ref") or data.get("default_branch", "main"),
            "sourceUrls": [f"https://github.com/{resolved_repo}"],
            "curated": curated,
        }

    metadata = fetch_json(f"https://api.github.com/repos/{resolved_repo}")
    ref = version
    if not ref:
        try:
            latest = fetch_json(f"https://api.github.com/repos/{resolved_repo}/releases/latest")
            ref = latest.get("tag_name")
        except Exception:  # noqa: BLE001 - no release is common, fall back to the branch head
            ref = None
    if not ref:
        ref = metadata.get("default_branch") or "main"
    commit = fetch_json(f"https://api.github.com/repos/{resolved_repo}/commits/{ref}")
    license_data = metadata.get("license") or {}
    return {
        "repo": resolved_repo,
        "description": metadata.get("description") or "",
        "language": metadata.get("language"),
        "license": license_data.get("spdx_id") if license_data.get("spdx_id") != "NOASSERTION" else None,
        "defaultBranch": metadata.get("default_branch") or "main",
        "sha": commit.get("sha"),
        "ref": ref,
        "sourceUrls": [metadata.get("html_url") or f"https://github.com/{resolved_repo}"],
        "curated": curated,
    }


def runtime_for(resolved: dict[str, Any]) -> str:
    language = (resolved.get("language") or "").lower()
    if language in {"typescript", "javascript"}:
        return "node"
    if language in {"python", "python3"}:
        return "python"
    if language in {"go", "golang"}:
        return "go"
    return "unknown"


def build_client_config_entry(client: str, command: list[str], env: dict[str, str]) -> dict[str, Any]:
    if client == "opencode":
        return {
            "type": "local",
            "command": command,
            "environment": env,
            "protocol": "auto",
            "timeout": {"startup": 60000, "catalog": 60000},
        }
    if client == "vscode":
        entry: dict[str, Any] = {
            "type": "stdio",
            "command": command[0],
            "args": command[1:],
        }
        if env:
            entry["env"] = env
        return entry
    # antigravity, claude-code, claude-desktop, cursor, gemini-cli, pi
    entry = {
        "command": command[0],
        "args": command[1:],
    }
    if env:
        entry["env"] = env
    return entry


def default_config_for(client: str, explicit_config: str | None) -> Path:
    if explicit_config:
        return Path(explicit_config)
    if client == "opencode" and os.environ.get("OPENCODE_CONFIG"):
        return Path(os.environ["OPENCODE_CONFIG"])
    return CLIENT_CONFIG_DEFAULTS.get(client, DEFAULT_CONFIG)


def build_plan(args: argparse.Namespace, resolved: dict[str, Any]) -> dict[str, Any]:
    repo = resolved["repo"]
    runtime = runtime_for(resolved)
    name = safe_name(repo)
    label = safe_name(repo.split("/")[-1])
    install_dir = Path(args.install_dir) / f"{label}-{resolved['sha'][:8]}"
    client = getattr(args, "client", "opencode") or "opencode"
    custom_entry = getattr(args, "entry", None)

    clone = [
        "git",
        "clone",
        "--depth",
        "1",
        f"https://github.com/{repo}.git",
        str(install_dir),
    ]
    checkout = ["git", "-C", str(install_dir), "fetch", "--depth", "1", "origin", resolved["sha"]]
    checkout_pin = ["git", "-C", str(install_dir), "checkout", resolved["sha"]]

    if custom_entry:
        command = shlex.split(custom_entry)
        commands = [clone, checkout, checkout_pin]
        if runtime == "node":
            commands.extend([["npm", "install", "--prefix", str(install_dir)], ["npm", "run", "build", "--prefix", str(install_dir)]])
        elif runtime == "go":
            commands.append(["go", "build", "-C", str(install_dir), "-o", str(install_dir / label), "."])
        elif runtime == "python":
            commands.append(["uv", "sync", "--directory", str(install_dir)])
        entry_confirmed = True
    elif runtime == "node":
        commands = [
            clone,
            checkout,
            checkout_pin,
            ["npm", "install", "--prefix", str(install_dir)],
            ["npm", "run", "build", "--prefix", str(install_dir)],
        ]
        command = ["node", str(install_dir / "dist" / "index.js")]
        entry_confirmed = True
    elif runtime == "go":
        bin_path = install_dir / label
        commands = [
            clone,
            checkout,
            checkout_pin,
            ["go", "build", "-C", str(install_dir), "-o", str(bin_path), "."],
        ]
        command = [str(bin_path)]
        entry_confirmed = True
    elif runtime == "python":
        commands = [clone, checkout, checkout_pin]
        command = [
            "uv",
            "run",
            "--directory",
            str(install_dir),
            "python",
            "-m",
            "<module-confirm-manually>",
        ]
        entry_confirmed = False
    else:
        commands = [clone, checkout, checkout_pin]
        command = ["<entry-confirm-manually>"]
        entry_confirmed = False

    env: dict[str, str] = {}
    curated = resolved.get("curated") or {}
    if (curated.get("features") or {}).get("readOnlyMode"):
        env["VBOX_READONLY"] = "1"

    config_entry = build_client_config_entry(client, command, env)
    config_path = default_config_for(client, getattr(args, "config", None))

    risk_notes = [
        "Community project; review its source before approval.",
        "Pinned to a commit SHA; no floating branch is installed.",
        "No credentials are passed in arguments or environment.",
        "The MCP client is not reloaded automatically; the operator controls reload.",
    ]
    for blindspot in curated.get("blindspots", [])[:3]:
        risk_notes.append(f"Curated blind spot: {blindspot}")

    plan_id = f"prov-{resolved['sha'][:8]}-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"
    plan: dict[str, Any] = {
        "id": plan_id,
        "createdAt": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "repo": repo,
        "ref": resolved["ref"],
        "pinnedSha": resolved["sha"],
        "runtime": runtime,
        "client": client,
        "license": resolved.get("license"),
        "description": resolved.get("description"),
        "sourceUrls": resolved["sourceUrls"],
        "installDir": str(install_dir),
        "serverName": name,
        "commands": commands,
        "configPath": str(config_path.resolve()),
        "configEntry": config_entry,
        "entryConfirmed": entry_confirmed and "<" not in " ".join(command),
        "dryRun": True,
        "riskNotes": risk_notes,
    }
    plan["planHash"] = plan_hash(plan)
    return plan


def write_plan_file(plan: dict[str, Any], plans_dir: Path) -> Path:
    plans_dir.mkdir(parents=True, exist_ok=True)
    path = plans_dir / f"{plan['id']}.json"
    if path.exists():
        # Avoid collisions during batch plan-stack within the same second
        suffix = safe_name(plan["serverName"])[:12]
        plan["id"] = f"{plan['id']}-{suffix}"
        plan["planHash"] = plan_hash(plan)
        path = plans_dir / f"{plan['id']}.json"
    path.write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
    return path


def create_plan(args: argparse.Namespace) -> int:
    resolved = resolve_repo(args.repo, args.version, args.fixtures)
    plan = build_plan(args, resolved)
    path = write_plan_file(plan, Path(args.plans_dir))

    print(f"Plan: {plan['id']}")
    print(f"File: {path}")
    print(f"Hash: {plan['planHash']}")
    print(f"Client: {plan['client']} ({plan['configPath']})")
    print(f"Repo: {plan['repo']} pinned to {plan['pinnedSha']} ({plan['ref']})")
    print(f"Runtime: {plan['runtime']} License: {plan['license'] or 'unknown'}")
    if not plan["entryConfirmed"]:
        print("WARNING: entry point is not confirmed; edit the plan or re-run with --entry before approval.")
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


def create_stack_plan(args: argparse.Namespace) -> int:
    repos = [item.strip() for item in args.repos.split(",") if item.strip()]
    if not repos:
        raise ValueError("--repos must contain at least one owner/name")
    plans_dir = Path(args.plans_dir)
    created: list[dict[str, str]] = []
    for repo in repos:
        resolved = resolve_repo(repo, None, args.fixtures)
        plan = build_plan(args, resolved)
        path = write_plan_file(plan, plans_dir)
        created.append(
            {
                "id": plan["id"],
                "repo": plan["repo"],
                "runtime": plan["runtime"],
                "entryConfirmed": str(plan["entryConfirmed"]),
                "planFile": str(path),
                "planHash": plan["planHash"],
            }
        )
    print(json.dumps({"client": args.client, "stackPlans": created}, indent=2))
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


def insert_server_into_config(config: dict[str, Any], client: str, server_name: str, entry: dict[str, Any]) -> None:
    if client == "opencode":
        servers = config.setdefault("mcp", {}).setdefault("servers", {})
    elif client == "vscode":
        servers = config.setdefault("servers", {})
    else:
        servers = config.setdefault("mcpServers", {})
    if server_name in servers:
        raise ValueError(f"server {server_name} already exists; refusing to overwrite")
    servers[server_name] = entry


def empty_config_for(client: str) -> dict[str, Any]:
    if client == "opencode":
        return {"mcp": {"servers": {}}}
    if client == "vscode":
        return {"servers": {}}
    return {"mcpServers": {}}


def apply_plan(args: argparse.Namespace) -> int:
    plan = load_plan(Path(args.plan))
    verify_approval(plan, args.approve)
    client = plan.get("client") or "opencode"

    config_path = Path(plan["configPath"])
    if not config_path.exists():
        if getattr(args, "init_config", False):
            config_path.parent.mkdir(parents=True, exist_ok=True)
            config_path.write_text(json.dumps(empty_config_for(client), indent=2) + "\n", encoding="utf-8")
        else:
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
    insert_server_into_config(config, client, plan["serverName"], plan["configEntry"])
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


def add_plan_flags(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--client", choices=SUPPORTED_CLIENTS, default="opencode")
    parser.add_argument("--config", help="override target client config path")
    parser.add_argument("--install-dir", default="/tmp/opencode/provision/servers")
    parser.add_argument("--plans-dir", default=str(DEFAULT_PLANS))
    parser.add_argument("--fixtures", type=Path, help="offline fixture directory with github.json")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    plan = sub.add_parser("plan", help="resolve a pinned plan without executing it")
    plan.add_argument("--repo", required=True, help="owner/name or curated id")
    plan.add_argument("--version", help="tag or ref; defaults to latest release or default branch")
    plan.add_argument("--entry", help="explicit confirmed entry command, e.g. 'uv run --directory ... python -m pkg'")
    add_plan_flags(plan)

    stack = sub.add_parser("plan-stack", help="resolve pinned plans for a comma-separated stack of repos")
    stack.add_argument("--repos", required=True, help="comma-separated owner/name list")
    add_plan_flags(stack)

    show = sub.add_parser("show", help="show a stored plan")
    show.add_argument("--plan", required=True)

    approve = sub.add_parser("approve", help="mark a reviewed plan as executable")
    approve.add_argument("--plan", required=True)
    approve.add_argument("--approve", help="must equal the plan id")

    apply = sub.add_parser("apply", help="execute an approved plan")
    apply.add_argument("--plan", required=True)
    apply.add_argument("--approve", help="must equal the plan id")
    apply.add_argument("--plans-dir", default=str(DEFAULT_PLANS))
    apply.add_argument("--init-config", action="store_true", help="initialize an empty client config if missing")

    rollback = sub.add_parser("rollback", help="restore config from a plan backup")
    rollback.add_argument("--plan", required=True)
    rollback.add_argument("--approve", help="must equal the plan id")

    args = parser.parse_args()
    handlers = {
        "plan": create_plan,
        "plan-stack": create_stack_plan,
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
