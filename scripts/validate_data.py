#!/usr/bin/env python3
"""Lightweight validation for data/servers.json with no external dependencies."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "servers.json"
STEERING = ROOT / "data" / "steering.json"

REQUIRED = {
    "id",
    "name",
    "repo",
    "description",
    "features",
    "blindspots",
    "lastChecked",
}
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def main() -> int:
    errors: list[str] = []
    data = json.loads(DATA.read_text(encoding="utf-8"))

    if not DATE_RE.fullmatch(str(data.get("generatedAt", ""))):
        errors.append("generatedAt must be a YYYY-MM-DD date")

    servers = data.get("servers")
    if not isinstance(servers, list) or not servers:
        print("ERROR: servers must be a non-empty array")
        return 1

    ids: set[str] = set()
    repos: set[str] = set()
    for index, server in enumerate(servers):
        label = server.get("repo", f"#{index}") if isinstance(server, dict) else f"#{index}"
        if not isinstance(server, dict):
            errors.append(f"{label}: entry is not an object")
            continue
        missing = REQUIRED - server.keys()
        if missing:
            errors.append(f"{label}: missing fields {', '.join(sorted(missing))}")
        if server.get("id") in ids:
            errors.append(f"{label}: duplicate id {server.get('id')}")
        ids.add(server.get("id"))
        if server.get("repo") in repos:
            errors.append(f"{label}: duplicate repo {server.get('repo')}")
        repos.add(server.get("repo"))
        if not DATE_RE.fullmatch(str(server.get("lastChecked", ""))):
            errors.append(f"{label}: lastChecked is not YYYY-MM-DD")
        if not isinstance(server.get("features"), dict) or not all(
            isinstance(value, bool) for value in server.get("features", {}).values()
        ):
            errors.append(f"{label}: features must be an object of booleans")
        if not isinstance(server.get("blindspots"), list):
            errors.append(f"{label}: blindspots must be an array")
        for key in ("stars", "forks", "contributors", "commits90d", "releases", "toolCount"):
            value = server.get(key)
            if value is not None and (not isinstance(value, int) or isinstance(value, bool) or value < 0):
                errors.append(f"{label}: {key} must be an integer >= 0 or null")

    for key in ("crossEcosystemBlindspots", "sources"):
        if key in data and not isinstance(data[key], (list, dict)):
            errors.append(f"{key}: wrong type")

    steering = json.loads(STEERING.read_text(encoding="utf-8"))
    for key in ("version", "requiredProfileFields", "hardGates", "routes"):
        if key not in steering:
            errors.append(f"steering.json: missing {key}")
    if not DATE_RE.fullmatch(str(steering.get("asOf", ""))):
        errors.append("steering.json: asOf must be a YYYY-MM-DD date")
    if not isinstance(steering.get("requiredProfileFields"), list) or not steering["requiredProfileFields"]:
        errors.append("steering.json: requiredProfileFields must be a non-empty array")
    if not isinstance(steering.get("hardGates"), list):
        errors.append("steering.json: hardGates must be an array")
    else:
        for index, gate in enumerate(steering["hardGates"]):
            if not isinstance(gate, dict) or not {"id", "when", "action", "reason"} <= gate.keys():
                errors.append(f"steering.json: hardGates[{index}] is missing required keys")
    optional = set(steering.get("optionalProfileFields") or [])
    for field in steering.get("autoRequiredOptional") or []:
        if field not in optional:
            errors.append(f"steering.json: autoRequiredOptional field {field} is not in optionalProfileFields")
    task_classes = set((steering.get("questions", {}).get("task_class", {}).get("criteria") or {}).keys())
    task_required = steering.get("taskRequiredFields") or {}
    if not isinstance(task_required, dict):
        errors.append("steering.json: taskRequiredFields must be an object")
    else:
        for task, fields in task_required.items():
            if task not in task_classes:
                errors.append(f"steering.json: taskRequiredFields references unknown task class {task}")
            if not isinstance(fields, list) or not fields:
                errors.append(f"steering.json: taskRequiredFields.{task} must be a non-empty array")
                continue
            for field in fields:
                if field not in optional and field not in steering["requiredProfileFields"]:
                    errors.append(f"steering.json: taskRequiredFields.{task} field {field} is not defined")
    for route in ("needs_input", "review", "auto"):
        if route not in (steering.get("routes") or {}):
            errors.append(f"steering.json: missing route {route}")
    weights = (steering.get("compositeScoring") or {}).get("weights") or {}
    if not isinstance(weights, dict) or not weights or not all(
        isinstance(value, (int, float)) and value >= 0 for value in weights.values()
    ):
        errors.append("steering.json: compositeScoring.weights must contain non-negative numbers")

    if errors:
        print("Data validation errors:")
        for error in errors:
            print(f"- {error}")
        return 1

    print(
        f"OK: {len(servers)} servers, snapshot {data['generatedAt']}, "
        f"steering {steering['version']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
