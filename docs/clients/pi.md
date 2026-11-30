# Pi coding agent

Pi supports MCP natively (stdio and streamable HTTP).

```bash
pi mcp add awesome-vbox -- node C:/mcp/awesome-virtualbox-mcp/mcp/dist/index.js
pi mcp list
pi
```

Or edit `~/.pi/agent/mcp.json` (user) / `.pi/mcp.json` (project, requires project trust):

```json
{
  "mcpServers": {
    "awesome-vbox": {
      "command": "node",
      "args": ["C:/mcp/awesome-virtualbox-mcp/mcp/dist/index.js"],
      "description": "Neutral map of VirtualBox MCP servers: features, activity, and blind spots."
    }
  }
}
```

Pi uses `codemode` exposure by default. If you want tools visible directly, set `"exposure": "direct"` or `"toolExposure"` for specific tools. Run `/reload` after changing config outside the session.
