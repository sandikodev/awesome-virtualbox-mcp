#!/usr/bin/env python3
"""Validasi ringan untuk data/servers.json tanpa dependency eksternal."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "servers.json"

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
        errors.append("generatedAt harus berformat YYYY-MM-DD")

    servers = data.get("servers")
    if not isinstance(servers, list) or not servers:
        print("ERROR: servers harus array tidak kosong")
        return 1

    ids: set[str] = set()
    repos: set[str] = set()
    for index, server in enumerate(servers):
        label = server.get("repo", f"#{index}") if isinstance(server, dict) else f"#{index}"
        if not isinstance(server, dict):
            errors.append(f"{label}: entri bukan objek")
            continue
        missing = REQUIRED - server.keys()
        if missing:
            errors.append(f"{label}: field kurang {', '.join(sorted(missing))}")
        if server.get("id") in ids:
            errors.append(f"{label}: id duplikat {server.get('id')}")
        ids.add(server.get("id"))
        if server.get("repo") in repos:
            errors.append(f"{label}: repo duplikat {server.get('repo')}")
        repos.add(server.get("repo"))
        if not DATE_RE.fullmatch(str(server.get("lastChecked", ""))):
            errors.append(f"{label}: lastChecked bukan YYYY-MM-DD")
        if not isinstance(server.get("features"), dict) or not all(
            isinstance(value, bool) for value in server.get("features", {}).values()
        ):
            errors.append(f"{label}: features harus object berisi boolean")
        if not isinstance(server.get("blindspots"), list):
            errors.append(f"{label}: blindspots harus array")
        for key in ("stars", "forks", "contributors", "commits90d", "releases", "toolCount"):
            value = server.get(key)
            if value is not None and (not isinstance(value, int) or isinstance(value, bool) or value < 0):
                errors.append(f"{label}: {key} harus integer >= 0 atau null")

    for key in ("crossEcosystemBlindspots", "sources"):
        if key in data and not isinstance(data[key], (list, dict)):
            errors.append(f"{key}: tipe salah")

    if errors:
        print("ERROR validasi data:")
        for error in errors:
            print(f"- {error}")
        return 1

    print(f"OK: {len(servers)} server, snapshot {data['generatedAt']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
