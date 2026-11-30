# Comparison matrix

As of **2026-11-30** — data from the GitHub API + each repo's README. `toolCount: null` means no exact figure was given.

| Server | ★ | Commits/90 days | Push | Tools | Runtime | OS | Read-only | Best for |
|---|---:|---:|---|---:|---|---|:---:|---|
| [sandraschi/virtualization-mcp](https://github.com/sandraschi/virtualization-mcp) | 20 | **137** | 2026-11-20 | – | Python 3.12 / FastMCP | Win, Linux | – | Multi-hypervisor + webapp |
| [chryaner/mcp-virtualbox](https://github.com/chryaner/mcp-virtualbox) | 9 | 7 | **2026-11-26** | 33 | Node 18 / npm | Win, Lin, Mac | – | Vision loop, OS install, e2e |
| [Rishaad-AWN/mcp-virtualbox](https://github.com/Rishaad-AWN/mcp-virtualbox) | 0 | 2 | 2026-11-07 | **54** | Go binary | Win, Lin, Mac | ✅ | Most tools + serial |
| [mb85/mcp-virtualbox](https://github.com/mb85/mcp-virtualbox) | 1 | 0 | 2026-07-24 | 41 | Go binary | Win, Lin, Mac | ✅ | No Python, WinRM |
| [danielharderpi-png/mcp-virtualbox](https://github.com/danielharderpi-png/mcp-virtualbox) | 0 | 5 | 2026-11-23 | 32 | Python 3.10 | Win, Lin, Mac | annotations | Forensics + security |
| [bryanjbelanger/desktop-hypervisor-mcp](https://github.com/bryanjbelanger/desktop-hypervisor-mcp) | 0 | 0 | 2026-08-16 | 9 | Go binary / .mcpb | Win, Lin, Mac | – | Registry, token-efficient |
| [usemanusai/Virtualbox-mcp-server](https://github.com/usemanusai/Virtualbox-mcp-server) | 8 | 0 | 2026-02-05 | 38 | Node + Vagrant | Win, Lin, Mac | – | Vagrant workflow |
| [axcel-blade/VirtualBox-MCP](https://github.com/axcel-blade/VirtualBox-MCP) | 0 | 8 | 2026-11-02 | – | TypeScript | Win, Lin | – | Persistent guest terminal |
| [fajaryoedha/vbox-mcp](https://github.com/fajaryoedha/vbox-mcp) | 0 | 2 | 2026-11-22 | 17 | Python + vboxapi | Linux | – | Boot screen via scancode |
| [nonoskygt/TCLLM](https://github.com/nonoskygt/TCLLM) | 0 | 25 | 2026-10-07 | 36+ | Node bundled | **Win only** | – | VM + browser + windows |
| [carterlasalle/system_information_mcp](https://github.com/carterlasalle/system_information_mcp) | 6 | 1 | 2026-11-14 | – | Python | Win, Lin, Mac | ✅ | Inventory only |

## Feature matrix

Legend: ✅ present · — absent / undocumented.

| Server | Lifecycle | Screenshot | Mouse | Keyboard | Guest exec | SSH/WinRM | Serial | Snapshot | Network | Multi-VMM |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| sandraschi | ✅ | ✅ | — | — | ✅ | — | — | ✅ | ✅ | ✅ |
| chryaner | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | — | ✅ | ✅ | — |
| Rishaad-AWN | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | — |
| mb85 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | — | ✅ | ✅ | — |
| danielharderpi-png | ✅ | ✅ | — | ✅ | ✅ | — | — | ✅ | ✅ | — |
| bryanjbelanger | ✅ | ✅ | — | — | ✅ | — | — | ✅ | ✅ | ✅ |
| usemanusai | ✅ | — | — | — | ✅ | — | — | ✅ | — | — |
| axcel-blade | ✅ | — | — | — | ✅ | ✅ | — | — | — | — |
| fajaryoedha | ✅ | ✅ | ✅ | ✅ | ✅ | — | — | — | — | — |
| TCLLM | ✅ | ✅ | — | ✅ | ✅ | ✅ | — | — | — | — |
| carterlasalle | — | — | — | — | — | — | — | — | — | — |

Important note: nearly all servers above control **guest VMs**, not the Windows host desktop. For host control (PowerShell, desktop click/typing, UI tree), see the `windows` MCP server (Windows-MCP) used by OpenCode on this machine. The two layers complement each other.
