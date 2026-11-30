# OpenAI Codex (CLI & IDE extension)

```bash
codex mcp add awesome-vbox -- node C:\mcp\awesome-virtualbox-mcp\mcp\dist\index.js
```

Or in `~/.codex/config.toml`:

```toml
[mcp_servers.awesome-vbox]
command = "node"
args = ["C:\\mcp\\awesome-virtualbox-mcp\\mcp\\dist\\index.js"]
```

Because this server is read-only and does not access VMs, you can allow it without worrying about changing state.
