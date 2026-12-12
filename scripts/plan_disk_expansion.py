#!/usr/bin/env python3
"""Read-only disk-expansion diagnosis, planning, and verification.

This script never mutates a VM. It runs only VBoxManage read commands, emits a
step plan with explicit approval gates, and can re-read host state to verify a
change made by a separate, consent-gated operations layer.

The VirtualBox Extension Pack is not a solution for disk expansion. The fix is
virtual disk capacity plus guest partition/filesystem extension.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEFAULT_OUT = Path("/tmp/opencode/disk-expansion")
VBOX_LINUX = Path("/usr/bin/VBoxManage")
VBOX_WINDOWS = Path("/mnt/c/Program Files/Oracle/VirtualBox/VBoxManage.exe")


def now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def digest(value: Any) -> str:
    return hashlib.sha256(canonical(value).encode("utf-8")).hexdigest()


def plan_digest(plan: dict[str, Any]) -> str:
    return digest({key: value for key, value in plan.items() if key != "planHash"})


def default_vboxmanage() -> str:
    if shutil.which("VBoxManage"):
        return shutil.which("VBoxManage")  # type: ignore[return-value]
    if VBOX_WINDOWS.exists():
        return str(VBOX_WINDOWS)
    return str(VBOX_LINUX)


def run_read_command(command: list[str], fixtures: Path | None, name: str) -> dict[str, Any]:
    if fixtures is not None:
        path = fixtures / f"{name}.txt"
        if not path.exists():
            return {"command": command, "exitCode": None, "stdout": "", "stderr": f"missing fixture: {name}.txt", "fixture": True}
        return {"command": command, "exitCode": 0, "stdout": path.read_text(encoding="utf-8"), "stderr": "", "fixture": True}
    completed = subprocess.run(command, check=False, capture_output=True, text=True)
    return {
        "command": command,
        "exitCode": completed.returncode,
        "stdout": completed.stdout,
        "stderr": completed.stderr,
        "fixture": False,
    }


def parse_showvminfo(text: str) -> dict[str, Any]:
    state = None
    snapshots = None
    disks: list[dict[str, str]] = []
    disk_pattern = re.compile(
        r"^(?:IDE|SATA|SCSI|NVMe|SAS|VirtIO)[^:]*\(\d+,\s*\d+\):\s+(.+?)(?:\s+\(UUID:\s*([^)]+)\))?\s*$"
    )
    for line in text.splitlines():
        match = re.match(r"^State:\s+(.+)$", line)
        if match:
            state = match.group(1).strip()
        match = re.match(r"^Snapshots:\s+(\d+)", line)
        if match:
            snapshots = int(match.group(1))
        match = disk_pattern.match(line.strip())
        if match:
            disks.append({"path": match.group(1).strip(), "uuid": (match.group(2) or "").strip() or None})
    return {"state": state, "snapshotCount": snapshots, "disks": disks}


def parse_showhdinfo(text: str) -> dict[str, Any]:
    capacity = None
    fmt = None
    uuid = None
    for line in text.splitlines():
        match = re.match(r"^Capacity:\s+(\d+)\s*MB", line.strip())
        if match:
            capacity = int(match.group(1))
        match = re.match(r"^Format:\s+(\S+)", line.strip())
        if match:
            fmt = match.group(1)
        match = re.match(r"^UUID:\s+(\S+)", line.strip())
        if match:
            uuid = match.group(1)
    return {"capacityMb": capacity, "format": fmt, "uuid": uuid}


def collect(args: argparse.Namespace) -> dict[str, Any]:
    vbox = args.vboxmanage
    vm = args.vm_uuid
    info = run_read_command([vbox, "showvminfo", vm], args.fixtures, "showvminfo")
    volumes = run_read_command([vbox, "list", "volumes"], args.fixtures, "listvolumes")
    parsed = parse_showvminfo(info["stdout"])
    disks = []
    detail_commands: list[dict[str, Any]] = []
    for index, disk in enumerate(parsed["disks"]):
        detail = run_read_command(
            [vbox, "showhdinfo", disk["path"]], args.fixtures, f"showhdinfo{index}"
        )
        detail_commands.append(detail)
        disks.append({**disk, **parse_showhdinfo(detail["stdout"])})
    errors = [
        item["stderr"]
        for item in [info, volumes, *detail_commands]
        if item.get("stderr") and not item.get("fixture")
    ]
    return {
        "collectedAt": now(),
        "vmUuid": vm,
        "readOnly": True,
        "invokesMutation": False,
        "commands": [info, volumes],
        "state": parsed["state"],
        "snapshotCount": parsed["snapshotCount"],
        "disks": disks,
        "errors": errors,
    }


def render_diagnosis(data: dict[str, Any]) -> str:
    lines = [
        "# Disk expansion diagnosis",
        "",
        f"Collected: {data['collectedAt']}",
        f"VM UUID: {data['vmUuid']}",
        f"Power state: {data['state'] or 'unknown'}",
        f"Snapshots: {data['snapshotCount'] if data['snapshotCount'] is not None else 'unknown'}",
        "",
        "Read-only: true. No VM was changed.",
        "",
        "| Disk | Format | Capacity (MB) | UUID |",
        "|---|---|---:|---|",
    ]
    if not data["disks"]:
        lines.append("| _none detected_ | - | - | - |")
    for disk in data["disks"]:
        lines.append(
            f"| {disk['path']} | {disk['format'] or '-'} | "
            f"{disk['capacityMb'] if disk['capacityMb'] is not None else '-'} | {disk['uuid'] or '-'} |"
        )
    lines += ["", "Note: the Extension Pack does not expand disks or filesystems.", ""]
    return "\n".join(lines)


def diagnose(args: argparse.Namespace) -> int:
    data = collect(args)
    directory = Path(args.out_dir)
    directory.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    json_path = directory / f"diagnosis-{stamp}.json"
    md_path = directory / f"diagnosis-{stamp}.md"
    json_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(render_diagnosis(data), encoding="utf-8")
    print(json.dumps({"json": str(json_path), "markdown": str(md_path), "disks": len(data["disks"])}, indent=2))
    return 0


def build_plan(args: argparse.Namespace) -> int:
    diagnosis = json.loads(Path(args.diagnosis).read_text(encoding="utf-8"))
    action = args.storage_action
    guest = args.guest_os
    plan_id = f"disk-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"
    steps: list[dict[str, Any]] = []

    if guest == "windows":
        guest_read = ["powershell", "-NoProfile", "-Command", "Get-Disk | Format-List; Get-Partition | Format-List; Get-Volume | Format-List"]
        guest_grow = ["powershell", "-NoProfile", "-Command", "Resize-Partition -DriveLetter C -Size <approved-size-mb>MB"]
    else:
        guest_read = ["bash", "-lc", "lsblk -o NAME,SIZE,TYPE,MOUNTPOINT; df -h"]
        guest_grow = ["bash", "-lc", "growpart <disk> <partition> && <resize-command> <mount>"]

    steps.append(
        {
            "id": "g1",
            "approvalId": None,
            "phase": "diagnose",
            "layer": "guest",
            "mutation": False,
            "risk": "low",
            "requiresApproval": False,
            "command": guest_read,
            "reason": "Record guest disk, partition, and filesystem sizes before any change.",
        }
    )
    if action == "expanded_vhd":
        steps.append(
            {
                "id": "h1",
                "approvalId": f"{plan_id}-h1",
                "phase": "execute",
                "layer": "host",
                "mutation": True,
                "risk": "high",
                "requiresApproval": True,
                "command": [args.vboxmanage, "modifyhd", "<disk-path>", "--resize", "<approved-size-mb>"],
                "reason": "Expand the virtual disk capacity; requires powered-off VM and an explicit size.",
            }
        )
    steps.append(
        {
            "id": "g2",
            "approvalId": f"{plan_id}-g2",
            "phase": "execute",
            "layer": "guest",
            "mutation": True,
            "risk": "high",
            "requiresApproval": True,
            "command": guest_grow,
            "reason": "Extend the guest partition and filesystem into the new space.",
        }
    )
    steps.append(
        {
            "id": "v1",
            "approvalId": None,
            "phase": "verify",
            "layer": "guest",
            "mutation": False,
            "risk": "low",
            "requiresApproval": False,
            "command": guest_read,
            "reason": "Re-read guest sizes and compare with g1 before declaring success.",
        }
    )

    plan: dict[str, Any] = {
        "id": plan_id,
        "createdAt": now(),
        "vmUuid": diagnosis["vmUuid"],
        "guestOs": guest,
        "storageAction": action,
        "branch": "new_vhd" if action == "new_vhd" else "expanded_vhd",
        "diagnosisFile": str(Path(args.diagnosis).resolve()),
        "snapshotWarning": (diagnosis.get("snapshotCount") or 0) > 0,
        "extensionPackIsNotTheFix": True,
        "credentialsInArguments": False,
        "guestExecutionRequiresSelectedMcp": True,
        "steps": steps,
    }
    plan["planHash"] = plan_digest(plan)
    directory = Path(args.out_dir)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{plan['id']}.json"
    path.write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"plan": str(path), "id": plan["id"], "hash": plan["planHash"], "steps": len(steps)}, indent=2))
    if plan["snapshotWarning"]:
        print("WARNING: snapshots exist; do not resize until the snapshot policy is confirmed.")
    return 0


def verify(args: argparse.Namespace) -> int:
    plan = json.loads(Path(args.plan).read_text(encoding="utf-8"))
    stored = plan.get("planHash")
    if not stored or plan_digest(plan) != stored:
        raise ValueError("plan hash mismatch")
    before = json.loads(Path(plan["diagnosisFile"]).read_text(encoding="utf-8"))
    args.vm_uuid = before["vmUuid"]
    after = collect(args)
    before_capacity = {item["path"]: item.get("capacityMb") for item in before["disks"]}
    after_capacity = {item["path"]: item.get("capacityMb") for item in after["disks"]}
    changed = [
        {"path": path_value, "before": before_capacity.get(path_value), "after": after_capacity.get(path_value)}
        for path_value in sorted(set(before_capacity) | set(after_capacity))
        if before_capacity.get(path_value) != after_capacity.get(path_value)
    ]
    report = {
        "verifiedAt": now(),
        "planId": plan["id"],
        "vmUuid": plan["vmUuid"],
        "readOnly": True,
        "hostCapacityChanges": changed,
        "guestVerificationRequired": True,
        "verdict": "host_changed" if changed else "host_unchanged",
        "note": "Guest filesystem free space must be verified through the selected guest-channel MCP.",
    }
    directory = Path(args.out_dir)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"verification-{plan['id']}.json"
    path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    print(f"Evidence: {path}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    diag = sub.add_parser("diagnose", help="read-only host diagnosis")
    diag.add_argument("--vm-uuid", required=True)
    diag.add_argument("--vboxmanage", default=default_vboxmanage())
    diag.add_argument("--fixtures", type=Path, help="offline fixture directory")
    diag.add_argument("--out-dir", default=str(DEFAULT_OUT))

    plan = sub.add_parser("plan", help="emit a gated step plan")
    plan.add_argument("--diagnosis", required=True)
    plan.add_argument("--guest-os", choices=["windows", "linux"], default="windows")
    plan.add_argument("--storage-action", choices=["new_vhd", "expanded_vhd"], default="expanded_vhd")
    plan.add_argument("--vboxmanage", default=default_vboxmanage())
    plan.add_argument("--out-dir", default=str(DEFAULT_OUT))

    verify_cmd = sub.add_parser("verify", help="re-read host state after an approved change")
    verify_cmd.add_argument("--plan", required=True)
    verify_cmd.add_argument("--vboxmanage", default=default_vboxmanage())
    verify_cmd.add_argument("--fixtures", type=Path, help="offline fixture directory for after-state")
    verify_cmd.add_argument("--out-dir", default=str(DEFAULT_OUT))

    args = parser.parse_args()
    handlers = {"diagnose": diagnose, "plan": build_plan, "verify": verify}
    try:
        return handlers[args.command](args)
    except Exception as error:  # noqa: BLE001
        print(f"REFUSED: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
