#!/usr/bin/env python3
"""Print a reviewable promotion diff without modifying the curated index.

Live discovery produces a review queue. This tool converts one reviewed queue
entry into a proposed `data/servers.json` patch. It refuses weak candidates and
never writes to the curated index.
"""

from __future__ import annotations

import argparse
import copy
import difflib
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CANDIDATES = ROOT / "data" / "discovery-candidates.json"
DEFAULT_INDEX = ROOT / "data" / "servers.json"
HARD_RISKS = {
    "license_unknown",
    "stale",
    "no_github_repo",
    "registry_claim_unverified",
    "date_unknown",
}
FEATURE_KEYS = [
    "lifecycle",
    "screen",
    "mouse",
    "keyboard",
    "guestExec",
    "ssh",
    "winrm",
    "serial",
    "snapshot",
    "network",
    "forensics",
    "multiHypervisor",
    "readOnlyMode",
    "toolAnnotations",
]


def safe_id(repo: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", repo.lower()).strip("-")


def find_candidate(payload: dict[str, Any], repo: str) -> dict[str, Any]:
    target = repo.lower()
    for item in payload.get("candidates", []):
        if str(item.get("repo") or "").lower() == target:
            return item
    raise ValueError(f"candidate not found: {repo}")


def proposed_entry(candidate: dict[str, Any], as_of: str) -> dict[str, Any]:
    repo = str(candidate["repo"])
    blindspots = [
        "Promoted from live discovery; tool list, client support, safety, and protocol behavior are not yet verified."
    ]
    blindspots.extend(
        f"Discovery risk flag: {flag}"
        for flag in candidate.get("riskFlags", [])
        if flag not in HARD_RISKS
    )
    return {
        "id": safe_id(repo),
        "name": repo.split("/")[-1],
        "repo": repo,
        "url": candidate.get("url") or f"https://github.com/{repo}",
        "description": candidate.get("description") or "Review required before use.",
        "stars": candidate.get("stars"),
        "forks": None,
        "contributors": None,
        "commits90d": None,
        "releases": None,
        "pushedAt": candidate.get("pushedAt"),
        "language": None,
        "license": candidate.get("license"),
        "runtime": "unknown",
        "transport": [],
        "os": [],
        "toolCount": None,
        "features": {key: False for key in FEATURE_KEYS},
        "clients": [],
        "blindspots": blindspots,
        "bestFor": "Review required before use.",
        "lastChecked": as_of,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", required=True, help="owner/name from the discovery queue")
    parser.add_argument("--candidates", type=Path, default=DEFAULT_CANDIDATES)
    parser.add_argument("--index", type=Path, default=DEFAULT_INDEX)
    parser.add_argument("--out", type=Path, help="optional path for the proposed JSON, never the index")
    parser.add_argument("--as-of", help="override the lastChecked date")
    args = parser.parse_args()

    try:
        candidates = json.loads(args.candidates.read_text(encoding="utf-8"))
        index = json.loads(args.index.read_text(encoding="utf-8"))
        candidate = find_candidate(candidates, args.candidate)

        if candidate.get("status") != "new_review":
            raise ValueError(
                f"refusing to promote {args.candidate}: status is {candidate.get('status')!r}, not 'new_review'"
            )
        risks = sorted(set(candidate.get("riskFlags", [])) & HARD_RISKS)
        if risks:
            raise ValueError(
                f"refusing to promote {args.candidate}: unresolved risk flags: {', '.join(risks)}"
            )
        if any(str(item.get("repo") or "").lower() == args.candidate.lower() for item in index["servers"]):
            raise ValueError(f"refusing to promote {args.candidate}: already present in the index")
        if args.out and args.out.resolve() == args.index.resolve():
            raise ValueError("--out must not be the curated index")

        as_of = args.as_of or candidates.get("asOf") or candidates.get("generatedAt", "")[:10]
        proposed = copy.deepcopy(index)
        proposed["servers"].append(proposed_entry(candidate, as_of))

        original_text = args.index.read_text(encoding="utf-8")
        proposed_text = json.dumps(proposed, indent=2, ensure_ascii=False) + "\n"
        diff = difflib.unified_diff(
            original_text.splitlines(),
            proposed_text.splitlines(),
            fromfile=str(args.index),
            tofile=f"{args.index} (proposed)",
            lineterm="",
        )
        print("\n".join(diff))
        print("\nCurated index unchanged. Review the diff before applying it manually.")
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(proposed_text, encoding="utf-8")
            print(f"Proposed JSON: {args.out}")
        return 0
    except Exception as error:  # noqa: BLE001 - a refusal must be explicit and non-mutating
        print(f"REFUSED: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
