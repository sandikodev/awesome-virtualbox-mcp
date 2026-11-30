# Review-only candidate promotion

Status: **implemented on 2026-11-30**. Script: `scripts/promote_candidate.py`.

Discovery never edits the curated index. Promotion is the explicit, reviewable step between a discovery queue entry and `data/servers.json`.

## What it does

```bash
python3 scripts/promote_candidate.py \
  --candidate guimadaleno/vma \
  --out /tmp/opencode/proposed-servers.json
```

The tool:

1. Finds the repository in `data/discovery-candidates.json`.
2. Refuses entries that are not `new_review`.
3. Refuses unresolved hard risks: `license_unknown`, `stale`, `no_github_repo`, `registry_claim_unverified`, and `date_unknown`.
4. Refuses candidates already present in the curated index.
5. Prints a unified diff against `data/servers.json`.
6. Optionally writes a proposed full index to `--out`.

It never writes to `data/servers.json`. If `--out` points at the curated index, it refuses.

## Proposed entry policy

A promoted entry is deliberately conservative:

- all feature flags are `false` until a human verifies the tool list;
- `clients`, `transport`, `os`, and `runtime` are empty or `unknown` until documented;
- a blind spot states that tool list, client support, safety, and protocol behavior are not yet verified;
- `lastChecked` comes from the discovery queue's `asOf` value.

This prevents an unverified registry claim from turning into a confident ranking.

## Tests

`scripts/tests/test_promote.py` verifies that a clean candidate produces a diff without touching the index, that a proposed file contains conservative defaults, and that risky, known, and already-curated candidates are refused.
