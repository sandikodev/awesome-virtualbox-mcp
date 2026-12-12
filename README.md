<div align="center">
  <img src="assets/logo-animated.svg" alt="awesome-virtualbox-mcp animated logo" width="140" height="140" />
  <h1>awesome-virtualbox-mcp</h1>
  <p><strong>The Agentic VirtualBox Control Plane, Capability Mapper &amp; Multi-Repo Auto-Provisioning Hub</strong></p>

  <p>
    <a href="https://github.com/sandikodev/awesome-virtualbox-mcp/actions/workflows/validate.yml"><img src="https://github.com/sandikodev/awesome-virtualbox-mcp/actions/workflows/validate.yml/badge.svg" alt="Validate" /></a>
    <a href="https://github.com/sandikodev/awesome-virtualbox-mcp/actions/workflows/refresh.yml"><img src="https://github.com/sandikodev/awesome-virtualbox-mcp/actions/workflows/refresh.yml/badge.svg" alt="Refresh" /></a>
    <a href="data/servers.json"><img src="https://img.shields.io/badge/data%20as%20of-2026--11--30-blue" alt="Data snapshot" /></a>
    <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-green" alt="MIT License" /></a>
    <img src="https://img.shields.io/badge/MCP%20Tools-8%20Read--Only-06B6D4" alt="8 Read-Only MCP Tools" />
  </p>
</div>

<p align="center">
  <img src="assets/hero-banner.png" alt="awesome-virtualbox-mcp hero banner" width="100%" />
</p>

**Why connect your agent to `awesome-virtualbox-mcp` instead of picking a single VirtualBox MCP repo blindly?**

No single community VirtualBox MCP server covers every workflow safely: one excels at GUI vision-loop ISO installs, another at 54-tool serial console + GNS3 lab networking, another at PCAP/memory forensics with tool annotations, and another at multi-hypervisor or boot-screen scancodes. **`awesome-virtualbox-mcp`** acts as the **agentic decision core and meta-orchestrator**:

1. **Inspects your real environment** (read-only) — detects VirtualBox version, registered/running VMs, GNS3 topologies, headless vs. GUI display mode, `vboxwebsrv` port `18083` exposure, and installed MCP clients (`scripts/inspect_vbox_env.py`).
2. **Enforces 12 deterministic hard gates** (`assess_environment` + `recommend_for_client`) — refuses to guess OS family, client protocol, license, credential handling, or token budgets.
3. **Maps multi-repo stacks** (`map_lab_capabilities`) — automatically composes the right primary + companion repos for **Personal Virtual Labs**, **GNS3 Topologies**, **Headless VirtualBox Clusters**, **GUI Desktop Automation**, **Forensics**, or **Disk Expansion**.
4. **Consent-gated auto-install across 8 clients** (`plan_provisioning` + `scripts/provision_mcp.py`) — resolves pinned commit SHAs, builds Node/Go/Python servers, backs up client configs, and writes ready-to-run entries for **Antigravity, OpenCode, Claude Code/Desktop, Cursor, VS Code, Gemini CLI, Pi, and Codex** with one-command rollback.

---

## Live Agentic Workflow

<p align="center">
  <img src="assets/agentic-workflow.gif" alt="Agentic VirtualBox orchestration workflow animation" width="100%" />
</p>

<p align="center">
  <img src="assets/agentic-pipeline.svg" alt="5-layer Agentic VirtualBox Control Plane pipeline" width="100%" />
</p>

---

## Supported VirtualBox Environments

<p align="center">
  <img src="assets/lab-scenarios.png" alt="Personal Virtual Lab, GNS3 Network Topology, Headless Server Cluster, and GUI Desktop Automation" width="100%" />
</p>

| Scenario | Display Mode | What `awesome-virtualbox-mcp` Maps | Key Capabilities |
|---|---|---|---|
| **Personal Virtual Lab** (`personal_lab`) | Headless / Hybrid / GUI | Primary lifecycle + guest-exec repo + optional GUI/forensics companion | VM lifecycle, snapshots, NAT/Host-Only networking, SSH/WinRM |
| **GNS3 Network Topologies** (`gns3_lab`) | Headless | `Rishaad-AWN/mcp-virtualbox` + `danielharderpi-png/mcp-virtualbox` | Serial router/switch console, Host-Only/Internal adapters, snapshots, PCAP forensics |
| **Headless Server Clusters** (`headless_lab`) | Headless (`VBoxHeadless` / VRDP) | `chryaner` / `Rishaad-AWN` / `axcel-blade` | Zero GUI required, persistent Bash/PowerShell/SSH/WinRM, rollback checkpoints |
| **GUI Desktop & ISO Install** (`gui_desktop` / `iso_install`) | GUI | `chryaner/mcp-virtualbox` (+ `fajaryoedha/vbox-mcp` on Linux boot scancodes) | Screenshot → click → type vision loop, boot-screen scancodes, e2e CI tested |
| **Security & Forensics Lab** (`forensics_lab`) | Headless / Hybrid | `danielharderpi-png/mcp-virtualbox` | MCP tool annotations, credential redaction, rate limiting, PCAP & memory dumps |
| **Multi-Hypervisor Stacks** (`multi_hypervisor`) | Hybrid | `sandraschi/virtualization-mcp` / `bryanjbelanger/desktop-hypervisor-mcp` | VirtualBox + VMware + Hyper-V + Proxmox + libvirt/KVM + Docker + noVNC |

---

## TL;DR — Curated Server Landscape

| Need | Pick |
|---|---|
| Most active community and widest hypervisor coverage | [`sandraschi/virtualization-mcp`](https://github.com/sandraschi/virtualization-mcp) |
| Most tested, OS installation from ISO via a vision loop | [`chryaner/mcp-virtualbox`](https://github.com/chryaner/mcp-virtualbox) |
| Largest tool set (54) + serial console (GNS3) + multi-client config | [`Rishaad-AWN/mcp-virtualbox`](https://github.com/Rishaad-AWN/mcp-virtualbox) |
| Safest by design (annotations, credential redaction, forensics) | [`danielharderpi-png/mcp-virtualbox`](https://github.com/danielharderpi-png/mcp-virtualbox) |
| Multi-hypervisor, token-efficient (9 tools), listed in the MCP Registry | [`bryanjbelanger/desktop-hypervisor-mcp`](https://github.com/bryanjbelanger/desktop-hypervisor-mcp) |
| All-in-one on Windows (VM + browser + windows) | [`nonoskygt/TCLLM`](https://github.com/nonoskygt/TCLLM) |
| Only need to know which VMs are registered | [`carterlasalle/system_information_mcp`](https://github.com/carterlasalle/system_information_mcp) |

Full detail: [`docs/matrix.md`](docs/matrix.md) · known blind spots: [`docs/blindspots.md`](docs/blindspots.md) · scoring method: [`docs/verdicts.md`](docs/verdicts.md) · developer profiles: [`docs/profiles.md`](docs/profiles.md).

---

## Mini MCP Server (8 Read-Only Tools)

All **8 tools** carry `readOnlyHint: true`, `destructiveHint: false`, `idempotentHint: true`, `openWorldHint: false`. This server **never invokes `VBoxManage`**, stores no credentials, and never modifies a VM or client config directly.

| Tool | Purpose |
|---|---|
| `list_virtualbox_mcp_servers` | List curated servers with activity metrics and keyword/need aliases (`gns3`, `headless`, `serial`, `forensics`) |
| `compare_servers` | Compare 2–5 servers across metrics, runtime, client support, and feature matrix |
| `get_blindspots` | Retrieve cross-ecosystem and per-server blind spots and contribution gaps |
| `assess_environment` | Validate host/guest/workflow/displayMode/labType profile and return typed `needs_input`, `review`, or `auto` route |
| `recommend_for_client` | Recommend ranked servers only from a confirmed `auto` profile after 12 hard gates |
| `map_lab_capabilities` | Map Personal Lab, GNS3, Headless, GUI, ISO, Forensics, or Multi-Hypervisor workflows into a composed multi-repo stack |
| `plan_provisioning` | Generate a read-only multi-client install plan, JSON/TOML config snippet, and exact consent-gated `provision_mcp.py` commands |
| `status` | Report data age, entry count, read-only guarantee, and metric sources |

---

## Quick Start

### 1. Build & Connect the MCP Server

```bash
cd mcp && npm install && npm run build
```

Add to your client (`mcp_config.json` for Antigravity, `~/.claude.json` for Claude Code, `~/.cursor/mcp.json`, `~/.pi/agent/mcp.json`, etc.):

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

Client-specific guides live in [`docs/clients/`](docs/clients/) and [`mcp/README.md`](mcp/README.md). VS Code uses `"servers"`; OpenCode uses `"mcp.servers"`.

### 2. Inspect Local Lab & Auto-Install a Mapped Stack (Consent-Gated)

```bash
# Step A: Read-only probe of local VirtualBox, GNS3, display mode, and MCP clients
python3 scripts/inspect_vbox_env.py

# Step B: Generate pinned SHA install plans for a GNS3/lab stack (dry run)
python3 scripts/provision_mcp.py plan-stack \
  --repos Rishaad-AWN/mcp-virtualbox,danielharderpi-png/mcp-virtualbox \
  --client antigravity

# Step C: Review, approve with exact plan ID, apply with config backup, and smoke-test
python3 scripts/provision_mcp.py approve --plan <plan.json> --approve <plan-id>
python3 scripts/provision_mcp.py apply   --plan <plan.json> --approve <plan-id> --init-config
node scripts/verify_install.mjs rishaad-awn-mcp-virtualbox --client antigravity --allow-mutating
```

---

## Architecture, Capabilities & Runbooks

- **Visual Assets**: [`assets/logo.png`](assets/logo.png) · [`assets/logo-animated.svg`](assets/logo-animated.svg) · [`assets/hero-banner.png`](assets/hero-banner.png) · [`assets/agentic-workflow.gif`](assets/agentic-workflow.gif) · [`assets/agentic-pipeline.svg`](assets/agentic-pipeline.svg) · [`assets/lab-scenarios.png`](assets/lab-scenarios.png)
- **Landscape & Steering**: [`data/servers.json`](data/servers.json) · [`data/steering.json`](data/steering.json) · [`docs/steering.md`](docs/steering.md) · [`docs/decision-adapter.md`](docs/decision-adapter.md)
- **Discovery & Promotion**: [`docs/discovery.md`](docs/discovery.md) · [`docs/discovery-report.md`](docs/discovery-report.md) · [`docs/promotion.md`](docs/promotion.md)
- **Provisioning & Verification**: [`docs/provisioning.md`](docs/provisioning.md) · [`docs/verification.md`](docs/verification.md)
- **Operations & Runbooks**: [`docs/capabilities.md`](docs/capabilities.md) · [`docs/architecture.md`](docs/architecture.md) · [`docs/runbooks/disk-expansion.md`](docs/runbooks/disk-expansion.md) · [`docs/guest-operations.md`](docs/guest-operations.md)
- **Validation & Summaries**: [`docs/simulations.md`](docs/simulations.md) · [`simulations/`](simulations/) · [`llms.txt`](llms.txt) · [`llms-full.txt`](llms-full.txt) · [`prs/`](prs/)

## Data Sources & Contributing

Metrics (stars, forks, contributors, commits in 90 days, releases, push dates) come from the GitHub API as of **2026-11-30** and are refreshed weekly via [`refresh.yml`](.github/workflows/refresh.yml). See [`CONTRIBUTING.md`](CONTRIBUTING.md) to report blind spots, Windows/Linux host test evidence, or active servers.

MIT licensed. Maintained by [@sandikodev](https://github.com/sandikodev).
