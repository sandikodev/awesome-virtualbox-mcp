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

Note: Windows paths in JSON may use `/` or `\\`. Do not use a single `\`.
