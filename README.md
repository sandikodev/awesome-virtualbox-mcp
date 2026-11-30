# awesome-virtualbox-mcp

[![refresh](https://github.com/sandikodev/awesome-virtualbox-mcp/actions/workflows/refresh.yml/badge.svg)](https://github.com/sandikodev/awesome-virtualbox-mcp/actions/workflows/refresh.yml)
[![data](https://img.shields.io/badge/data%20as%20of-2026--11--30-blue)](data/servers.json)
[![license](https://img.shields.io/badge/license-MIT-green)](LICENSE)

A neutral, community-maintained map of **MCP servers for VirtualBox**: which projects are most active, which have the broadest feature coverage, what blind spots they carry, and which one fits your client (OpenCode, Antigravity App/IDE/CLI, Claude Code, Codex, Gemini CLI, Pi, Cursor, VS Code).

This repository is not a fork of any individual server. It is a **neutral index plus an installable read-only MCP discovery server** that agents can query directly.

---

## TL;DR — choose one

| Need | Pick |
|---|---|
| Most active community and widest hypervisor coverage | [`sandraschi/virtualization-mcp`](https://github.com/sandraschi/virtualization-mcp) |
| Most tested, OS installation from ISO via a vision loop | [`chryaner/mcp-virtualbox`](https://github.com/chryaner/mcp-virtualbox) |
| Largest tool set + serial console + multi-client config | [`Rishaad-AWN/mcp-virtualbox`](https://github.com/Rishaad-AWN/mcp-virtualbox) |
| Safest by design (annotations, credential redaction, forensics) | [`danielharderpi-png/mcp-virtualbox`](https://github.com/danielharderpi-png/mcp-virtualbox) |
| Multi-hypervisor, token-efficient, listed in the MCP Registry | [`bryanjbelanger/desktop-hypervisor-mcp`](https://github.com/bryanjbelanger/desktop-hypervisor-mcp) |
| All-in-one on Windows (VM + browser + windows) | [`nonoskygt/TCLLM`](https://github.com/nonoskygt/TCLLM) |
| Only need to know which VMs are registered | [`carterlasalle/system_information_mcp`](https://github.com/carterlasalle/system_information_mcp) |

Full detail: [`docs/matrix.md`](docs/matrix.md) · known blind spots: [`docs/blindspots.md`](docs/blindspots.md) · scoring method: [`docs/verdicts.md`](docs/verdicts.md) · developer profiles: [`docs/profiles.md`](docs/profiles.md).

## Architecture, capabilities, and runbooks

This repository is the decision core of a larger agentic workflow. The read-only MCP server decides which external MCP to use; the surrounding scripts implement the rest of the loop with explicit approval gates. See [`docs/capabilities.md`](docs/capabilities.md) for what works today, [`docs/architecture.md`](docs/architecture.md) for the layer map, [`docs/discovery.md`](docs/discovery.md) for live candidate discovery, [`docs/promotion.md`](docs/promotion.md) for review-only index patches, [`docs/decision-adapter.md`](docs/decision-adapter.md) for the optional Jev/Laya-shaped adapter, [`docs/provisioning.md`](docs/provisioning.md) for consent-gated installation, [`docs/verification.md`](docs/verification.md) for post-install smoke tests and advisory feedback, [`docs/simulations.md`](docs/simulations.md) plus [`simulations/`](simulations/) for the completed 100-case validation, [`docs/runbooks/disk-expansion.md`](docs/runbooks/disk-expansion.md) for the first end-to-end operator scenario, and [`docs/guest-operations.md`](docs/guest-operations.md) for the non-executing operation contract.

## Environment-first steering

Recommendations are gated by a JEV/Laya-shaped decision layer: the agent must first collect the user's host, guest, workflow, client, and safety context, then call `assess_environment`. Missing required facts return `needs_input` and stop the ranking. See [`docs/steering.md`](docs/steering.md) and [`data/steering.json`](data/steering.json).

## Mini MCP server

Six tools, all **read-only**, backed only by the local [`data/`](data/) snapshot:

| Tool | Purpose |
|---|---|
| `list_virtualbox_mcp_servers` | List servers with the latest metrics |
| `compare_servers` | Compare servers across metrics and feature dimensions |
| `get_blindspots` | Retrieve blind spots and contribution ideas |
| `recommend_for_client` | Recommend a server from a confirmed environment profile |
| `assess_environment` | Validate the profile and return a typed `route` decision |
| `status` | Report data age and metric sources |

This server **never invokes `VBoxManage`**, stores no credentials, and never changes a VM. It only reads the local index.

## Install in your client

```json
{
  "mcpServers": {
    "awesome-virtualbox-mcp": {
      "command": "node",
      "args": ["/path/to/awesome-virtualbox-mcp/mcp/dist/index.js"]
    }
  }
}
```

Client-specific examples live in [`docs/clients/`](docs/clients/) and [`mcp/README.md`](mcp/README.md). VS Code uses the `servers` key, not `mcpServers`. Antigravity uses `mcp_config.json` with the `mcpServers` key; Pi uses `~/.pi/agent/mcp.json` or `pi mcp add`. Agents can also read the compact summaries in [`llms.txt`](llms.txt) and [`llms-full.txt`](llms-full.txt).

## Data sources

Metrics (stars, forks, contributors, commits in 90 days, releases, push dates) come from the GitHub API as of **2026-11-30**. Tool counts come from each project's README. The [`refresh.yml`](.github/workflows/refresh.yml) workflow updates the data weekly through an automated pull request.

## Contributing

See [`CONTRIBUTING.md`](CONTRIBUTING.md). The most valuable contributions are blind-spot corrections, e2e evidence from Windows hosts, and additions of genuinely active servers.

## Repository map

- Machine-readable snapshot: [`data/servers.json`](data/servers.json)
- Metric and feature matrix: [`docs/matrix.md`](docs/matrix.md)
- Blind spots and contribution gaps: [`docs/blindspots.md`](docs/blindspots.md)
- Heuristic scores and rubric: [`docs/verdicts.md`](docs/verdicts.md)
- Developer profile mapping: [`docs/profiles.md`](docs/profiles.md)
- Capabilities and boundaries: [`docs/capabilities.md`](docs/capabilities.md)
- Architecture and roadmap: [`docs/architecture.md`](docs/architecture.md)
- Live discovery: [`docs/discovery.md`](docs/discovery.md) and [`docs/discovery-report.md`](docs/discovery-report.md)
- Review-only promotion: [`docs/promotion.md`](docs/promotion.md)
- Optional decision adapter: [`docs/decision-adapter.md`](docs/decision-adapter.md)
- Consent-gated provisioning: [`docs/provisioning.md`](docs/provisioning.md)
- Post-install verification: [`docs/verification.md`](docs/verification.md)
- 100-case simulation results: [`docs/simulations.md`](docs/simulations.md) and [`simulations/`](simulations/)
- Disk-expansion runbook: [`docs/runbooks/disk-expansion.md`](docs/runbooks/disk-expansion.md)
- Guest operations contract: [`docs/guest-operations.md`](docs/guest-operations.md)
- Agent-readable summaries: [`llms.txt`](llms.txt) / [`llms-full.txt`](llms-full.txt)
- Ready-to-use external list submissions: [`prs/`](prs/)

MIT licensed. Maintained by [@sandikodev](https://github.com/sandikodev).
