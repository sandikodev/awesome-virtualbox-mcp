# OpenAI Codex (CLI & IDE extension)

```bash
codex mcp add awesome-vbox -- node C:\mcp\awesome-virtualbox-mcp\mcp\dist\index.js
```

Atau di `~/.codex/config.toml`:

```toml
[mcp_servers.awesome-vbox]
command = "node"
args = ["C:\\mcp\\awesome-virtualbox-mcp\\mcp\\dist\\index.js"]
```

Karena server ini read-only dan tidak mengakses VM, Anda bisa mengizinkannya tanpa khawatir mengubah state.
