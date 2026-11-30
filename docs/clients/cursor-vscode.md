# Cursor & VS Code (GitHub Copilot)

## Cursor

`~/.cursor/mcp.json` (global) or `.cursor/mcp.json` (project):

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

Note: VS Code uses the **`servers`** key, not `mcpServers`.

`.vscode/mcp.json` or via *MCP: Open User Configuration*:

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
