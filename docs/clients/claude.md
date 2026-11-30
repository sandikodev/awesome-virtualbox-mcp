# Claude Code / Claude Desktop

## Claude Code

```bash
claude mcp add --scope user awesome-vbox -- node C:\mcp\awesome-virtualbox-mcp\mcp\dist\index.js
```

Atau di `.mcp.json` proyek:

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

Sunting `claude_desktop_config.json` dengan blok `mcpServers` yang sama, lalu restart aplikasi.

Permission yang disarankan di `.claude/settings.json`:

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
