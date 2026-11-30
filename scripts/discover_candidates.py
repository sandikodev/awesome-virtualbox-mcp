#!/usr/bin/env python3
"""Read-only discovery of VirtualBox MCP candidates.

This script never modifies data/servers.json. It writes a reviewable candidate
file and a dated report so a human can decide what, if anything, to promote
into the curated index.

Sources:
  - GitHub repository search (public REST API)
  - MCP Registry (public v0.1 API)
  - Glama (only when GLAMA_API_KEY is set; attribution is recorded)

Usage:
  python3 scripts/discover_candidates.py
  python3 scripts/discover_candidates.py --fixtures ./tests/fixtures/discovery
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
KNOWN_FILE = ROOT / "data" / "servers.json"
DEFAULT_OUT_JSON = ROOT / "data" / "discovery-candidates.json"
DEFAULT_OUT_MD = ROOT / "docs" / "discovery-report.md"
SELF_REPOS = {"sandikodev/awesome-virtualbox-mcp"}
VBOX_TERMS = ("virtualbox", "vbox")
STALE_DAYS = 180


def as_of() -> str:
    return date.today().isoformat()


def parse_date(value: str | None) -> date | None:
    if not value or not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).date()
    except ValueError:
        try:
            return date.fromisoformat(value[:10])
        except ValueError:
            return None


def fetch_json(url: str, headers: dict[str, str] | None, timeout: int, fixtures: Path | None) -> Any:
    if fixtures is not None:
        name = "github.json" if "api.github.com" in url else "registry.json" if "registry.modelcontextprotocol.io" in url else "glama.json"
        path = fixtures / name
        if not path.exists():
            raise FileNotFoundError(f"missing fixture: {name}")
        return json.loads(path.read_text(encoding="utf-8"))

    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "awesome-virtualbox-mcp-discovery/1.0 (read-only)",
            **(headers or {}),
        },
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def github_candidates(fetch, errors: list[dict[str, str]]) -> tuple[list[dict[str, Any]], list[str]]:
    queries = [
        "virtualbox mcp in:name,description",
        "vbox mcp in:name,description",
    ]
    found: dict[str, dict[str, Any]] = {}
    endpoints: list[str] = []
    for query in queries:
        params = urllib.parse.urlencode(
            {"q": query, "per_page": 50, "sort": "updated"}
        )
        url = f"https://api.github.com/search/repositories?{params}"
        endpoints.append(url)
        try:
            payload = fetch(url, {})
        except Exception as error:  # noqa: BLE001 - network failures are reported, not fatal
            errors.append({"source": "github", "url": url, "error": str(error)})
            continue
        for item in payload.get("items", []):
            full_name = item.get("full_name")
            if not full_name:
                continue
            description = (item.get("description") or "").strip()
            haystack = f"{full_name} {description}".lower()
            if not any(term in haystack for term in VBOX_TERMS):
                continue
            pushed = parse_date(item.get("pushed_at"))
            license_id = None
            license_data = item.get("license")
            if isinstance(license_data, dict):
                license_id = license_data.get("spdx_id")
            found[full_name] = {
                "repo": full_name,
                "source": "github",
                "url": item.get("html_url") or f"https://github.com/{full_name}",
                "description": description,
                "pushedAt": pushed.isoformat() if pushed else None,
                "license": license_id if license_id and license_id != "NOASSERTION" else None,
                "stars": item.get("stargazers_count"),
                "evidence": [url, item.get("html_url") or f"https://github.com/{full_name}"],
            }
    return list(found.values()), endpoints


def registry_candidates(fetch, errors: list[dict[str, str]], max_pages: int) -> tuple[list[dict[str, Any]], list[str]]:
    found: dict[str, dict[str, Any]] = {}
    endpoints: list[str] = []
    cursor: str | None = None
    for _ in range(max_pages):
        params = {"limit": "100"}
        if cursor:
            params["cursor"] = cursor
        url = f"https://registry.modelcontextprotocol.io/v0.1/servers?{urllib.parse.urlencode(params)}"
        endpoints.append(url)
        try:
            payload = fetch(url, {})
        except Exception as error:  # noqa: BLE001
            errors.append({"source": "registry", "url": url, "error": str(error)})
            break
        for entry in payload.get("servers", []):
            server = entry.get("server") or {}
            name = str(server.get("name") or "")
            description = str(server.get("description") or "")
            haystack = f"{name} {description}".lower()
            if not any(term in haystack for term in VBOX_TERMS):
                continue
            official = (entry.get("_meta") or {}).get("io.modelcontextprotocol.registry/official") or {}
            updated = parse_date(official.get("updatedAt"))
            repo = name if re_repo(name) else None
            found[name] = {
                "repo": repo,
                "source": "registry",
                "url": server.get("websiteUrl") or f"https://registry.modelcontextprotocol.io/?server={urllib.parse.quote(name)}",
                "description": description,
                "pushedAt": updated.isoformat() if updated else None,
                "license": None,
                "stars": None,
                "evidence": [url, f"https://registry.modelcontextprotocol.io/?server={urllib.parse.quote(name)}"],
            }
        cursor = (payload.get("metadata") or {}).get("nextCursor")
        if not cursor:
            break
    return list(found.values()), endpoints


def re_repo(value: str) -> bool:
    parts = value.split("/")
    return len(parts) == 2 and all(parts) and not value.startswith("io.")


def glama_candidates(fetch, errors: list[dict[str, str]], api_key: str | None) -> tuple[list[dict[str, Any]], list[str], str]:
    if not api_key:
        return [], [], "skipped: GLAMA_API_KEY is not set"
    url = "https://glama.ai/api/mcp/v1/servers?query=virtualbox&first=100&sort=search-relevance:desc"
    try:
        payload = fetch(url, {"Authorization": f"Bearer {api_key}"})
    except Exception as error:  # noqa: BLE001
        errors.append({"source": "glama", "url": url, "error": str(error)})
        return [], [url], "error: see errors"
    if isinstance(payload, dict) and payload.get("error"):
        message = str(payload["error"].get("message") or payload["error"])
        errors.append({"source": "glama", "url": url, "error": message})
        return [], [url], f"error: {message[:160]}"
    found: list[dict[str, Any]] = []
    for item in payload.get("data", payload.get("servers", [])):
        if not isinstance(item, dict):
            continue
        text = json.dumps(item).lower()
        if not any(term in text for term in VBOX_TERMS):
            continue
        slug = item.get("slug") or item.get("id") or ""
        url_item = item.get("url") or f"https://glama.ai/mcp/servers/{slug}"
        found.append(
            {
                "repo": None,
                "source": "glama",
                "url": url_item,
                "description": str(item.get("description") or item.get("summary") or "")[:400],
                "pushedAt": None,
                "license": None,
                "stars": None,
                "evidence": [url_item, "https://glama.ai/mcp"],
            }
        )
    return found, [url], "ok: attribution required in every rendered view"


def enrich(candidate: dict[str, Any], known: set[str], today: date) -> dict[str, Any]:
    repo = candidate.get("repo")
    pushed = parse_date(candidate.get("pushedAt"))
    freshness_days = (today - pushed).days if pushed else None
    risks: list[str] = []
    if not candidate.get("license"):
        risks.append("license_unknown")
    if freshness_days is None:
        risks.append("date_unknown")
    elif freshness_days > STALE_DAYS:
        risks.append("stale")
    if not repo:
        risks.append("no_github_repo")
    if candidate["source"] == "registry":
        risks.append("registry_claim_unverified")

    if repo and repo.lower() in SELF_REPOS:
        status = "excluded_self"
    elif repo and repo.lower() in known:
        status = "known"
    else:
        status = "new_review"

    return {
        **candidate,
        "repo": repo,
        "freshnessDays": freshness_days,
        "status": status,
        "riskFlags": risks,
    }


def render_report(payload: dict[str, Any]) -> str:
    lines = [
        "# Live discovery report",
        "",
        f"Generated: {payload['generatedAt']}",
        f"Snapshot reference: {payload['snapshotReference']}",
        "",
        "This report is **read-only**. Nothing here was added to `data/servers.json`.",
        "Promote a candidate only after checking its repo, license, tool list, client support, and evidence.",
        "",
        "## Source status",
        "",
        "| Source | Status | Endpoint count |",
        "|---|---|---:|",
    ]
    for name, info in payload["sources"].items():
        lines.append(f"| {name} | {info['status']} | {len(info['endpoints'])} |")

    lines += ["", "## Summary", "", "| Metric | Count |", "|---|---:|"]
    for key, value in payload["summary"].items():
        lines.append(f"| {key} | {value} |")

    lines += [
        "",
        "## New candidates for review",
        "",
        "| Repository / entry | Source | Last push | License | Stars | Risks | Evidence |",
        "|---|---|---|---|---:|---|---|",
    ]
    new_items = [item for item in payload["candidates"] if item["status"] == "new_review"]
    if not new_items:
        lines.append("| _none_ | - | - | - | - | - | - |")
    for item in new_items:
        label = item["repo"] or item["url"]
        evidence = item["url"] if item["url"] else (item["evidence"][0] if item["evidence"] else "-")
        lines.append(
            f"| {label} | {item['source']} | {item['pushedAt'] or '-'} | "
            f"{item['license'] or '-'} | {item['stars'] if item['stars'] is not None else '-'} | "
            f"{', '.join(item['riskFlags']) or '-'} | [{evidence}]({evidence}) |"
        )

    lines += ["", "## Known candidates seen again", "", "| Repository | Source | Last push |", "|---|---|---|"]
    for item in [i for i in payload["candidates"] if i["status"] == "known"]:
        lines.append(f"| {item['repo']} | {item['source']} | {item['pushedAt'] or '-'} |")

    if payload["errors"]:
        lines += ["", "## Errors", ""]
        for error in payload["errors"]:
            lines.append(f"- {error['source']}: {error['error']} ({error['url']})")

    lines += [
        "",
        "## Glama attribution",
        "",
        "When Glama data is used, every page that displays it must visibly attribute Glama and link the record's Glama listing.",
        "See https://glama.ai/policies/terms-of-service",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixtures", type=Path, help="directory with github.json/registry.json/glama.json")
    parser.add_argument("--out-json", type=Path, default=DEFAULT_OUT_JSON)
    parser.add_argument("--out-md", type=Path, default=DEFAULT_OUT_MD)
    parser.add_argument("--max-registry-pages", type=int, default=3)
    parser.add_argument("--timeout", type=int, default=30)
    args = parser.parse_args()

    known_data = json.loads(KNOWN_FILE.read_text(encoding="utf-8"))
    known = {str(item["repo"]).lower() for item in known_data["servers"]}
    errors: list[dict[str, str]] = []
    fixture_dir = args.fixtures.resolve() if args.fixtures else None

    def fetch(url: str, headers: dict[str, str]) -> Any:
        return fetch_json(url, headers, args.timeout, fixture_dir)

    github, github_urls = github_candidates(fetch, errors)
    registry, registry_urls = registry_candidates(fetch, errors, args.max_registry_pages)
    glama, glama_urls, glama_status = glama_candidates(fetch, errors, os.environ.get("GLAMA_API_KEY"))

    today = date.today()
    combined = [enrich(item, known, today) for item in [*github, *registry, *glama]]
    combined.sort(key=lambda item: (item["status"], item["repo"] or item["url"]))

    summary = {
        "total": len(combined),
        "new_review": sum(1 for item in combined if item["status"] == "new_review"),
        "known": sum(1 for item in combined if item["status"] == "known"),
        "excluded_self": sum(1 for item in combined if item["status"] == "excluded_self"),
        "errors": len(errors),
    }
    payload = {
        "generatedAt": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "asOf": as_of(),
        "snapshotReference": known_data.get("asOf") or known_data.get("generatedAt"),
        "readOnly": True,
        "sources": {
            "github": {"status": "ok" if not any(e["source"] == "github" for e in errors) else "partial", "endpoints": github_urls},
            "registry": {"status": "ok" if not any(e["source"] == "registry" for e in errors) else "partial", "endpoints": registry_urls},
            "glama": {"status": glama_status, "endpoints": glama_urls},
        },
        "summary": summary,
        "candidates": combined,
        "errors": errors,
    }

    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    args.out_md.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    args.out_md.write_text(render_report(payload), encoding="utf-8")

    print(
        f"OK: {summary['total']} candidates ({summary['new_review']} new, "
        f"{summary['known']} known, {summary['excluded_self']} self-excluded), {summary['errors']} errors"
    )
    print(f"JSON: {args.out_json}")
    print(f"Report: {args.out_md}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
