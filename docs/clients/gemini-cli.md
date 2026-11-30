# Gemini CLI

```bash
gemini mcp add -s user awesome-vbox node C:\mcp\awesome-virtualbox-mcp\mcp\dist\index.js
```

Atau tambahkan ke `~/.gemini/settings.json`:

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

Cek dengan `/mcp` di dalam sesi Gemini CLI.
