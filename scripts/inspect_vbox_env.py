#!/usr/bin/env python3
"""Read-only inspector for local VirtualBox, GNS3, display mode, and MCP clients.

This script never mutates any VM, never starts/stops services, and never handles
credentials. It gathers local host facts so an operator can feed an accurate,
confirmed profile into `assess_environment` and `map_lab_capabilities`.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import re
import shutil
import socket
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

VBOX_WINDOWS = Path("/mnt/c/Program Files/Oracle/VirtualBox/VBoxManage.exe")
CLIENT_BINARIES = {
    "antigravity": ("agy", "antigravity"),
    "opencode": ("opencode",),
    "claude-code": ("claude",),
    "codex": ("codex",),
    "gemini-cli": ("gemini",),
    "pi": ("pi",),
    "cursor": ("cursor",),
    "vscode": ("code",),
}


def find_vboxmanage() -> str | None:
    found = shutil.which("VBoxManage") or shutil.which("VBoxManage.exe")
    if found:
        return found
    if VBOX_WINDOWS.exists():
        return str(VBOX_WINDOWS)
    return None


def run_readonly(cmd: list[str], fixtures: Path | None, fixture_name: str) -> tuple[int | None, str, str]:
    if fixtures is not None:
        path = fixtures / f"{fixture_name}.txt"
        if not path.exists():
            return None, "", f"missing fixture: {fixture_name}.txt"
        return 0, path.read_text(encoding="utf-8"), ""
    completed = subprocess.run(cmd, check=False, capture_output=True, text=True)
    return completed.returncode, completed.stdout, completed.stderr


def parse_vm_list(text: str) -> list[dict[str, str]]:
    vms: list[dict[str, str]] = []
    pattern = re.compile(r'^"(.+?)"\s+\{([^}]+)\}\s*$')
    for line in text.splitlines():
        match = pattern.match(line.strip())
        if match:
            vms.append({"name": match.group(1), "uuid": match.group(2)})
    return vms


def check_port_open(host: str, port: int, timeout: float = 0.25) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def detect_gns3(fixtures: Path | None) -> dict[str, Any]:
    if fixtures is not None:
        path = fixtures / "gns3.json"
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
        return {"detected": False, "binaries": [], "projectCount": 0}

    bins = [name for name in ("gns3", "gns3server", "ubridge") if shutil.which(name)]
    project_dirs = [Path.home() / "GNS3" / "projects", Path.home() / ".config" / "GNS3"]
    projects = 0
    gns3_dir = Path.home() / "GNS3" / "projects"
    if gns3_dir.is_dir():
        projects = sum(1 for item in gns3_dir.iterdir() if item.is_dir())
    detected = bool(bins) or any(p.exists() for p in project_dirs)
    return {"detected": detected, "binaries": bins, "projectCount": projects}


def detect_clients(fixtures: Path | None) -> list[str]:
    if fixtures is not None:
        path = fixtures / "clients.json"
        if path.exists():
            return list(json.loads(path.read_text(encoding="utf-8")))
        return []
    found: list[str] = []
    for client, binaries in CLIENT_BINARIES.items():
        if any(shutil.which(binary) for binary in binaries):
            found.append(client)
    return found


def detect_display_mode(fixtures: Path | None) -> str:
    if fixtures is not None:
        path = fixtures / "display.txt"
        if path.exists():
            return path.read_text(encoding="utf-8").strip()
    if sys.platform.startswith("win") or sys.platform == "darwin":
        return "hybrid"
    if os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"):
        return "hybrid"
    return "headless"


def inspect_environment(fixtures: Path | None = None, vboxmanage_override: str | None = None) -> dict[str, Any]:
    vbox_bin = vboxmanage_override or (str(fixtures / "VBoxManage") if fixtures else find_vboxmanage())
    vbox_version = None
    registered_vms: list[dict[str, str]] = []
    running_vms: list[dict[str, str]] = []
    errors: list[str] = []

    if vbox_bin:
        rc, out, err = run_readonly([vbox_bin, "--version"], fixtures, "version")
        if rc == 0 and out.strip():
            vbox_version = out.strip().splitlines()[0].strip()
        elif err:
            errors.append(err.strip())

        rc, out, err = run_readonly([vbox_bin, "list", "vms"], fixtures, "vms")
        if rc == 0:
            registered_vms = parse_vm_list(out)
        elif err:
            errors.append(err.strip())

        rc, out, err = run_readonly([vbox_bin, "list", "runningvms"], fixtures, "runningvms")
        if rc == 0:
            running_vms = parse_vm_list(out)
        elif err:
            errors.append(err.strip())

    gns3 = detect_gns3(fixtures)
    clients = detect_clients(fixtures)
    display_mode = detect_display_mode(fixtures)
    vboxwebsrv_listening = False if fixtures is not None else check_port_open("127.0.0.1", 18083)

    host_os = platform.system() or "Linux"
    suggested_task = "gns3_lab" if gns3["detected"] else ("headless_lab" if display_mode == "headless" else "personal_lab")
    suggested_profile = {
        "host": {
            "os": host_os,
            "virtualboxVersion": vbox_version or "unknown",
            "accessMode": "local-stdio",
            "privileges": "standard-user",
            "vboxwebsrvAllowed": False,
            "displayMode": display_mode,
        },
        "guest": {
            "os": "Linux" if gns3["detected"] else "unknown-confirm",
            "mode": "existing-vm" if registered_vms else "new-or-iso",
            **(
                {"existingVmUuid": registered_vms[0]["uuid"]}
                if registered_vms
                else {}
            ),
        },
        "workflow": {
            "taskClass": suggested_task,
            "labType": "gns3" if gns3["detected"] else "personal_lab",
        },
        "client": {
            "name": clients[0] if clients else "antigravity",
            "protocolRevision": "2025-11-25",
            "lazyToolLoading": True,
        },
        "safety": {
            "readOnlyRequired": False,
            "allowGuestCredentials": False,
        },
        "constraints": {
            "tokenBudget": 60,
            "productionUse": False,
        },
        "evidence": {
            "requireE2e": False,
        },
    }

    warnings: list[str] = []
    if vboxwebsrv_listening:
        warnings.append(
            "Port 18083 (vboxwebsrv) is listening locally. Verify websrvauthlibrary is not null before allowing remote or mouse-via-vboxwebsrv MCP access."
        )
    if not vbox_bin:
        warnings.append("VBoxManage was not found in PATH or standard Windows/WSL paths.")

    return {
        "inspectedAt": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "readOnly": True,
        "invokesMutation": False,
        "host": {
            "os": host_os,
            "release": platform.release(),
            "displayMode": display_mode,
            "vboxManagePath": vbox_bin,
            "virtualboxVersion": vbox_version,
            "vboxwebsrvPort18083Listening": vboxwebsrv_listening,
        },
        "virtualbox": {
            "registeredCount": len(registered_vms),
            "runningCount": len(running_vms),
            "registeredVms": registered_vms,
            "runningVms": running_vms,
        },
        "gns3": gns3,
        "detectedClients": clients,
        "warnings": warnings,
        "errors": errors,
        "suggestedProfileDraft": suggested_profile,
        "note": "Confirm guest.os and safety constraints with the operator before calling recommend_for_client.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixtures", type=Path, help="offline fixture directory for deterministic inspection")
    parser.add_argument("--vboxmanage", help="override VBoxManage binary path")
    parser.add_argument("--out", type=Path, help="optional path to write JSON report")
    args = parser.parse_args()

    fixtures = args.fixtures.resolve() if args.fixtures else None
    report = inspect_environment(fixtures=fixtures, vboxmanage_override=args.vboxmanage)
    text = json.dumps(report, indent=2) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8")
        print(f"Inspection written to {args.out}")
    else:
        print(text, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
