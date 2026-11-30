# Google Antigravity (App / IDE / CLI)

Antigravity uses `mcp_config.json` with the `mcpServers` key.

- App/IDE: `Customizations → MCP Servers → View raw config`
- CLI: `~/.gemini/config/mcp_config.json`
- SDK/workspace: `.agents/mcp_config.json`

```json
{
  "mcpServers": {
    "awesome-vbox": {
      "command": "node",
      "args": ["C:\\mcp\\awesome-virtualbox-mcp\\mcp\\dist\\index.js"]
    }
  }
}
```

In the CLI, run `agy` then `/mcp` to see the status. Antigravity lazy-loads tools by default, so these 6 tools do not burden the system prompt.

Useful options: `enabledTools`, `disabledTools`, `timeoutSeconds`, and `tools.<name>.eager`.
