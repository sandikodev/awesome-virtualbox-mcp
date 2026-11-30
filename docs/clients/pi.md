# Pi coding agent

Pi mendukung MCP secara native (stdio dan streamable HTTP).

```bash
pi mcp add awesome-vbox -- node C:/mcp/awesome-virtualbox-mcp/mcp/dist/index.js
pi mcp list
pi
```

Atau sunting `~/.pi/agent/mcp.json` (user) / `.pi/mcp.json` (proyek, perlu project trust):

```json
{
  "mcpServers": {
    "awesome-vbox": {
      "command": "node",
      "args": ["C:/mcp/awesome-virtualbox-mcp/mcp/dist/index.js"],
      "description": "Peta netral MCP server VirtualBox: fitur, aktivitas, dan blindspot."
    }
  }
}
```

Pi memakai exposure `codemode` secara default. Jika ingin tool terlihat langsung, set `"exposure": "direct"` atau `"toolExposure"` untuk tool tertentu. `/reload` setelah mengubah config di luar sesi.
