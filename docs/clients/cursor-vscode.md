# Cursor & VS Code (GitHub Copilot)

## Cursor

`~/.cursor/mcp.json` (global) atau `.cursor/mcp.json` (proyek):

```json
{
  "mcpServers": {
    "awesome-vbox": {
      "type": "stdio",
      "command": "node",
      "args": ["C:\\mcp\\awesome-virtualbox-mcp\\mcp\\dist\\index.js"]
    }
  }
}
```

## VS Code

Perhatikan: VS Code memakai key **`servers`**, bukan `mcpServers`.

`.vscode/mcp.json` atau lewat *MCP: Open User Configuration*:

```json
{
  "servers": {
    "awesome-vbox": {
      "type": "stdio",
      "command": "node",
      "args": ["C:\\mcp\\awesome-virtualbox-mcp\\mcp\\dist\\index.js"]
    }
  }
}
```
