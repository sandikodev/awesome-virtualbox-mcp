# Blind spots & contribution gaps

This document deliberately includes things that are **not** in the upstream READMEs or that only came to light during the 2026-11-30 survey.

## Per server

### sandraschi/virtualization-mcp
- Python 3.12+ and FastMCP are the heaviest installation burden on this list.
- VirtualBox is only one backend; there is no click/type *vision loop*.
- Just two contributors account for 137 commits/90 days → low bus factor.

### chryaner/mcp-virtualbox
- Shared folders on Windows guests are recorded as **failing** in its own README.
- There is no `VBOX_READONLY` switch yet; safeguards must be applied on the client side.
- Precise absolute mouse input requires a USB tablet for VMs created outside `vm_create`.

### Rishaad-AWN/mcp-virtualbox
- Very new (Nov 2026), 0 stars, no public CI/e2e evidence yet.
- 54 tools → large schema burden; requires lazy/deferred tool exposure in the client.
- Single contributor.

### mb85/mcp-virtualbox
- No commits since 24 Jul 2026.
- `NOASSERTION` license → needs clarification before production adoption.
- Still shares lineage with chryaner.

### danielharderpi-png/mcp-virtualbox
- No release tag yet.
- Has a bias toward provisioning Kali Linux agent VMs.
- Relies on MCP annotations rather than a global read-only switch.

### bryanjbelanger/desktop-hypervisor-mcp
- No screenshot→click→type loop; certain operations go through `execute_command`.
- No commits since 16 Aug 2026 despite 8 releases.

### usemanusai/Virtualbox-mcp-server
- Requires Vagrant 2.3+, so it is not suitable for existing VMs outside Vagrant.
- No license listed.
- Stale since Feb 2026.

### axcel-blade/VirtualBox-MCP
- Very thin documentation; the exact tool count is unclear.
- No read-only mode and no releases yet.

### fajaryoedha/vbox-mcp
- Linux/XPCOM-oriented; Windows hosts are undocumented.
- Pins `mcp` 1.x because the `2026-07-28` protocol breaks the Claude Code handshake.
- Very new, single contributor.

### nonoskygt/TCLLM
- Windows-only with Spanish-language documentation.
- The installer creates a scheduled task, API key, and persistent browser profile → larger trust surface.
- 7 releases but 0 community stars.

### carterlasalle/system_information_mcp
- Inventory/detection only, not VM control.
- One commit in 90 days.

## Ecosystem-wide blind spots

1. **No official Oracle server.** All are community projects, and nearly all have a bus factor of 1.
2. **Host vs. guest is blurry.** Most servers control guests via VBoxManage, not the Windows host desktop. This mapping must be explicit so agents do not pick the wrong layer.
3. **`vboxwebsrv` for mouse input** is often run with `websrvauthlibrary null` → anonymous authentication on port 18083. Needs a threat model.
4. **Guest credentials** on some servers are passed as `VBoxManage guestcontrol` arguments → risk appearing in logs/errors.
5. **MCP protocol drift.** The `2026-07-28` revision has already broken some clients; `fajaryoedha` was forced to pin 1.x.
6. **Tool count ≠ coverage.** 54 tools are unverified; 9 tools but present in the registry and token-efficient.
7. **Windows paths & localization.** Backslashes in JSON (`C:\\...`) and non-English docs remain common sources of errors.
8. **Link rot.** `violet-05/xiaozhi-butler-` is listed in the Glama directory but was already 404 on 2026-11-30.

## Contribution ideas

- Add a reproducible e2e matrix for Windows 11 hosts + VBox 7.2.x.
- Test each server's compatibility with MCP protocol `2026-07-28`.
- Write a detection script for `vboxwebsrv` running without anonymous auth.
- Translate the TCLLM README into English.
- Claim/update dead Glama entries.
