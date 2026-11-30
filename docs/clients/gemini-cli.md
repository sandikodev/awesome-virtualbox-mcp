# Gemini CLI

```bash
gemini mcp add -s user awesome-vbox node C:\mcp\awesome-virtualbox-mcp\mcp\dist\index.js
```

Or add to `~/.gemini/settings.json`:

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

Check with `/mcp` inside a Gemini CLI session.
