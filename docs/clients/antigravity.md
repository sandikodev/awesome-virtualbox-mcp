# Google Antigravity (App / IDE / CLI)

Antigravity memakai `mcp_config.json` dengan key `mcpServers`.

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

Di CLI, jalankan `agy` lalu `/mcp` untuk melihat status. Antigravity melakukan lazy loading untuk tool secara default, jadi 5 tool ini tidak membebani system prompt.

Opsi berguna: `enabledTools`, `disabledTools`, `timeoutSeconds`, dan `tools.<name>.eager`.
