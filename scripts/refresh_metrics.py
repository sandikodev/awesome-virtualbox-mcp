#!/usr/bin/env python3
"""Refresh GitHub metrics for data/servers.json and write the file only if it changes."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(os.environ.get("AWESOME_VBOX_DATA", ROOT / "data" / "servers.json"))
API = "https://api.github.com"
MAX_PAGES = 10


def request(url: str, token: str | None) -> tuple[object, str]:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "awesome-virtualbox-mcp-refresh",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as response:
        payload = json.loads(response.read().decode("utf-8"))
        return payload, response.headers.get("Link", "")


def api(path: str, token: str | None, params: dict[str, str] | None = None) -> tuple[object, str]:
    url = f"{API}{path}"
    if params:
        url += "?" + urllib.parse.urlencode(params)
    return request(url, token)


def next_url(link_header: str) -> str | None:
    for part in link_header.split(","):
        if 'rel="next"' in part and part.strip().startswith("<") and ">" in part:
            return part.strip()[1:].split(">", 1)[0]
    return None


def count_items(path: str, token: str | None, params: dict[str, str], key: str | None = None) -> int:
    total = 0
    seen: set[str] = set()
    url: str | None = None
    for _ in range(MAX_PAGES):
        if url is None:
            payload, link = api(path, token, params)
        else:
            payload, link = request(url, token)
        if not isinstance(payload, list):
            break
        for item in payload:
            if key and isinstance(item, dict) and item.get(key):
                marker = str(item[key])
                if marker in seen:
                    continue
                seen.add(marker)
            total += 1
        url = next_url(link)
        if not url:
            break
    return total


def main() -> int:
    token = os.environ.get("GITHUB_TOKEN")
    data = json.loads(DATA.read_text(encoding="utf-8"))
    now = datetime.now(timezone.utc)
    since = (now - timedelta(days=90)).strftime("%Y-%m-%dT%H:%M:%SZ")
    until = now.strftime("%Y-%m-%dT%H:%M:%SZ")

    for server in data.get("servers", []):
        repo = server.get("repo", "?")
        try:
            meta, _ = api(f"/repos/{repo}", token)
            if isinstance(meta, dict):
                server["stars"] = meta.get("stargazers_count", server.get("stars"))
                server["forks"] = meta.get("forks_count", server.get("forks"))
                pushed = meta.get("pushed_at")
                if pushed:
                    server["pushedAt"] = str(pushed)[:10]
        except urllib.error.HTTPError as exc:
            print(f"WARNING: metadata failed for {repo}: HTTP {exc.code}")
            continue

        try:
            server["contributors"] = count_items(
                f"/repos/{repo}/contributors", token, {"per_page": "100", "anon": "false"}, "id"
            )
        except urllib.error.HTTPError as exc:
            print(f"WARNING: contributors failed for {repo}: HTTP {exc.code}")

        try:
            server["releases"] = count_items(
                f"/repos/{repo}/releases", token, {"per_page": "100"}, "id"
            )
        except urllib.error.HTTPError as exc:
            print(f"WARNING: releases failed for {repo}: HTTP {exc.code}")

        try:
            server["commits90d"] = count_items(
                f"/repos/{repo}/commits",
                token,
                {"per_page": "100", "since": since, "until": until},
                "sha",
            )
        except urllib.error.HTTPError as exc:
            print(f"WARNING: commits failed for {repo}: HTTP {exc.code}")

        server["lastChecked"] = now.date().isoformat()
        print(f"OK {repo}: ★{server.get('stars', '—')} commit90d={server.get('commits90d', '—')}")

    data["generatedAt"] = now.date().isoformat()
    data.setdefault("sources", {})["metrics"] = f"GitHub REST API, {now.date().isoformat()}"
    DATA.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("Done. data/servers.json updated.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
