# Live read-only discovery

Status: **implemented on 2026-11-30**. Script: `scripts/discover_candidates.py`. Output: `data/discovery-candidates.json` and `docs/discovery-report.md`.

## What it does

The curated index `data/servers.json` stays authoritative. Discovery runs alongside it and produces a **review queue**, not an automatic update:

1. GitHub repository search for `virtualbox mcp` and `vbox mcp` in name and description.
2. MCP Registry v0.1, paginated, filtered for `virtualbox` or `vbox` in name and description.
3. Glama, **only** when `GLAMA_API_KEY` is set. Without a key the source is recorded as skipped, not silently ignored.

For each result the script records the source endpoint, repository or registry entry, description, last-push date, license, stars, freshness in days, risk flags, and evidence URLs. It classifies each entry as `new_review`, `known`, or `excluded_self`. It never writes to `data/servers.json`.

## Run it

```bash
python3 scripts/discover_candidates.py
python3 scripts/discover_candidates.py --fixtures ./scripts/tests/fixtures/discovery --out-json /tmp/candidates.json --out-md /tmp/report.md
```

Offline fixtures make the discovery logic testable without network access. Network errors are captured in the `errors` array and the script still produces a report.

## Latest run

The `2026-11-30` run found 23 entries: 12 new candidates for review, 10 known repositories seen again, and 1 self-excluded entry. Glama was skipped because no API key was configured. See [`docs/discovery-report.md`](discovery-report.md) for the dated table.

Newly surfaced examples include `guimadaleno/vma`, `sandraschi/vmcraft`, `centimos01/vbox-mcp`, and `kazuyakuza/vm-ssh-mcp`. None were promoted automatically. Each needs a license check, tool-list check, client-support check, and evidence review before entering the curated index.

## Safety and attribution

- All HTTP calls are `GET` requests to public APIs. No tokens are sent to GitHub or the Registry.
- Glama requires an API key and its data license requires visible attribution and a link to each Glama listing wherever it is displayed. The report includes that notice.
- `no_github_repo`, `license_unknown`, `stale`, and `registry_claim_unverified` risk flags make weak candidates obvious.
- Promotion into `data/servers.json` remains a human decision with a reviewable diff from [`docs/promotion.md`](promotion.md).

## Next step

Use `scripts/promote_candidate.py --candidate <repo>` to print a proposed patch after manual review. The tool refuses weak entries and never writes the curated index. After a candidate is promoted, the decision engine ranks it under the same hard gates as every other server. Discovery does not relax those gates.
