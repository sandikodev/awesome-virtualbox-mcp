# OpenCode

Add to `opencode.json` (global `~/.config/opencode/opencode.json` or project):

```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "servers": {
      "awesome-vbox": {
        "type": "local",
        "command": ["node", "C:/mcp/awesome-virtualbox-mcp/mcp/dist/index.js"],
        "environment": {}
      }
    }
  }
}
```

Check the connection:

```bash
opencode mcp list
```

In OpenCode V2, tools are named `<server>_<tool>`, e.g. `awesome-vbox_status`. By default the server enters **Code Mode**, so tools are invoked via `tools.awesome_vbox.status(...)`. Add `"codemode": false` to the server entry if you want the tools exposed directly as native declarations.

For older servers that have trouble with the new revision's handshake, add `"protocol": "legacy"`. For this server, `"protocol": "auto"` (the default) is sufficient.

Verified on 2026-11-30 with OpenCode v2.4.3: pinning `"protocol": "2026-07-28"` makes `opencode mcp list` report `Version negotiation failed: the server did not offer pinned protocol version 2026-07-28 via server/discover`. The reason is upstream: `@modelcontextprotocol/sdk` v1.x implements only up to `2025-11-25`; `2026-07-28` support is in SDK v2. Without the pin, the negotiated protocol is `2025-11-25` and all six tools connect. Keep this server unpinned until an SDK v2 migration is completed.

Note: Windows paths in JSON may use `/` or `\\`. Do not use a single `\`.
