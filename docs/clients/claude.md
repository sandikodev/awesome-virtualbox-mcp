# Claude Code / Claude Desktop

## Claude Code

```bash
claude mcp add --scope user awesome-vbox -- node C:\mcp\awesome-virtualbox-mcp\mcp\dist\index.js
```

Or in the project's `.mcp.json`:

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

## Claude Desktop

Edit `claude_desktop_config.json` with the same `mcpServers` block, then restart the app.

Recommended permissions in `.claude/settings.json`:

```json
{
  "permissions": {
    "allow": [
      "mcp__awesome-vbox__list_virtualbox_mcp_servers",
      "mcp__awesome-vbox__compare_servers",
      "mcp__awesome-vbox__get_blindspots",
      "mcp__awesome-vbox__recommend_for_client",
      "mcp__awesome-vbox__status"
    ]
  }
}
```
