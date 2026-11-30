# awesome-virtualbox-mcp discovery server

Server MCP kecil, **read-only**, yang menjawab pertanyaan "MCP VirtualBox mana yang cocok untuk saya?" langsung dari dalam agent.

- Tidak memanggil `VBoxManage`.
- Tidak mengubah VM.
- Tidak menyimpan kredensial.
- Satu sumber data: [`../data/servers.json`](../data/servers.json).

## Tool

| Tool | Fungsi |
|---|---|
| `list_virtualbox_mcp_servers` | Daftar server + metrik, dengan filter kata kunci opsional. |
| `compare_servers` | Bandingkan 2–5 server per metrik dan matriks fitur. |
| `get_blindspots` | Blindspot lintas ekosistem atau per server. |
| `recommend_for_client` | Rekomendasi berdasarkan client + kebutuhan bahasa alami. |
| `status` | Umur data, jumlah entri, dan sumber metrik. |

Semua tool punya anotasi MCP `readOnlyHint: true`, `destructiveHint: false`, `idempotentHint: true`, `openWorldHint: false`.

## Build & test

```bash
npm install
npm test
```

Menjalankan manual:

```bash
npm run build
node dist/index.js
```

Server memakai stdio. Log error ditulis ke stderr, bukan stdout.

## Konfigurasi client

Lihat [`../docs/clients/`](../docs/clients/). Contoh paling umum:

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

VS Code memakai key `servers`, bukan `mcpServers`.

## Path data

Secara default server membaca `../../data/servers.json` relatif terhadap `dist/index.js`. Untuk testing atau fork, set environment variable `AWESOME_VBOX_DATA` ke path JSON lain.
