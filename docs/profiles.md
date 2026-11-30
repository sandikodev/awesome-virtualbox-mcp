# Developer profiles → default choices

This mapping helps you choose based on **work habits**, not just star counts. Always check [`matrix.md`](matrix.md) and [`blindspots.md`](blindspots.md) before deciding.

| Developer profile | Default | Alternative | Why | When not to use |
|---|---|---|---|---|
| **Windows pragmatist, want something that just works** | [`chryaner/mcp-virtualbox`](https://github.com/chryaner/mcp-virtualbox) | [`Rishaad-AWN/mcp-virtualbox`](https://github.com/Rishaad-AWN/mcp-virtualbox) | Best tested, with e2e CI and evidence on Windows 11 + VBox 7.2 hosts. | Windows guest shared folders still problematic; needs a USB tablet for precise mouse input. |
| **Want the most tools & serial control** | [`Rishaad-AWN/mcp-virtualbox`](https://github.com/Rishaad-AWN/mcp-virtualbox) | `mb85/mcp-virtualbox` | 54 tools, serial console, GUI macros, `VBOX_READONLY`, the most complete client presets. | Very new repo; large schema burden for clients without lazy tool loading. |
| **Security-first / forensics lab** | [`danielharderpi-png/mcp-virtualbox`](https://github.com/danielharderpi-png/mcp-virtualbox) | `bryanjbelanger/desktop-hypervisor-mcp` | MCP annotations, credential redaction, rate limiting, PCAP/memory dumps, injection flag validation. | No global read-only switch; biased toward Kali provisioning. |
| **Token-efficient / registry-friendly** | [`bryanjbelanger/desktop-hypervisor-mcp`](https://github.com/bryanjbelanger/desktop-hypervisor-mcp) | `chryaner/mcp-virtualbox` | 9 tools, capability-based, listed in the MCP Registry, `.mcpb`. | No screenshot→click→type GUI interaction. |
| **One server for multiple hypervisors** | [`sandraschi/virtualization-mcp`](https://github.com/sandraschi/virtualization-mcp) | `bryanjbelanger/desktop-hypervisor-mcp` | VirtualBox + Hyper-V + VMware + Proxmox + libvirt + Docker + noVNC + webapp. | Heavy Python 3.12/FastMCP; bus factor 2; not a vision loop. |
| **Vagrant developer** | [`usemanusai/Virtualbox-mcp-server`](https://github.com/usemanusai/Virtualbox-mcp-server) | — | 38 tools, observability and file sync, built specifically for Vagrant. | Requires Vagrant 2.3+; stale; unclear license. |
| **Low-level Linux, prefer the Main API** | [`fajaryoedha/vbox-mcp`](https://github.com/fajaryoedha/vbox-mcp) | — | Direct `vboxapi`, scancodes work at the boot screen, screenshots can be cropped/zoomed. | XPCOM/Linux-oriented; pins `mcp` 1.x because the new protocol breaks the handshake. |
| **All-in-one Windows (VM + browser)** | [`nonoskygt/TCLLM`](https://github.com/nonoskygt/TCLLM) | — | REST + MCP + web panel + Playwright proxy + watchdog + agent auto-config. | Windows-only, Spanish docs, scheduled task + API key + persistent browser profile. |
| **Only need VM inventory** | [`carterlasalle/system_information_mcp`](https://github.com/carterlasalle/system_information_mcp) | this repo's mini-MCP | Lightweight and read-only. | Cannot start/stop/screenshot VMs. |

## Relationship to the host layer

The servers above control **guest VMs**. If your agent also needs to click the Windows host desktop, open applications, or read the UI tree, that is a separate layer (e.g. Windows-MCP). A common combination:

```text
Windows-MCP (host Windows)  +  chryaner/Rishaad (guest VM)
```

Do not substitute one for the other; they answer different questions.

## How to contribute based on your profile

- Using a Windows 11 host + VBox 7.2.x? Add your smoke test results to the `Report breakage` issue or open a PR correcting a blind spot.
- Using Linux/XPCOM? Test `fajaryoedha/vbox-mcp` with the latest MCP protocol and report the results.
- Care about security? Help build a threat model for anonymous `vboxwebsrv` and credential redaction.
- Using Vagrant? Keep the `usemanusai` entry accurate or propose archived status if it is truly inactive.
