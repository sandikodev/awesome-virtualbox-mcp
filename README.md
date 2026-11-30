# awesome-virtualbox-mcp

[![refresh](https://github.com/sandikodev/awesome-virtualbox-mcp/actions/workflows/refresh.yml/badge.svg)](https://github.com/sandikodev/awesome-virtualbox-mcp/actions/workflows/refresh.yml)
[![data](https://img.shields.io/badge/data%20as%20of-2026--11--30-blue)](data/servers.json)
[![license](https://img.shields.io/badge/license-MIT-green)](LICENSE)

Peta komunitas **MCP server untuk VirtualBox**: siapa paling aktif, siapa paling lengkap, blindspot masing-masing, dan mana yang cocok untuk client Anda (OpenCode, Antigravity App/IDE/CLI, Claude Code, Codex, Gemini CLI, Pi, Cursor, VS Code).

Repo ini bukan fork dari server mana pun. Ia adalah **indeks netral + mini MCP server discovery** yang bisa di-install dan dipanggil langsung dari agent Anda.

---

## 🇮🇩 Bahasa Indonesia

### TL;DR — pilih mana?

| Kebutuhan | Pilihan |
|---|---|
| Komunitas paling aktif & cakupan hypervisor terluas | [`sandraschi/virtualization-mcp`](https://github.com/sandraschi/virtualization-mcp) |
| Paling teruji, instalasi OS dari ISO via vision loop | [`chryaner/mcp-virtualbox`](https://github.com/chryaner/mcp-virtualbox) |
| Jumlah tool terbanyak + serial console + multi-client | [`Rishaad-AWN/mcp-virtualbox`](https://github.com/Rishaad-AWN/mcp-virtualbox) |
| Paling aman (annotasi, redaksi kredensial, forensik) | [`danielharderpi-png/mcp-virtualbox`](https://github.com/danielharderpi-png/mcp-virtualbox) |
| Multi-hypervisor, hemat token, ada di MCP Registry | [`bryanjbelanger/desktop-hypervisor-mcp`](https://github.com/bryanjbelanger/desktop-hypervisor-mcp) |
| Semua-dalam-satu di Windows (VM + browser + jendela) | [`nonoskygt/TCLLM`](https://github.com/nonoskygt/TCLLM) |
| Hanya ingin tahu VM apa yang terdaftar | [`carterlasalle/system_information_mcp`](https://github.com/carterlasalle/system_information_mcp) |

Detail lengkap: [`docs/matrix.md`](docs/matrix.md) · blindspot: [`docs/blindspots.md`](docs/blindspots.md) · cara nilai: [`docs/verdicts.md`](docs/verdicts.md) · profil developer: [`docs/profiles.md`](docs/profiles.md).

### Mini MCP server

Lima tool, semuanya **read-only**, sumber datanya [`data/servers.json`](data/servers.json):

| Tool | Fungsi |
|---|---|
| `list_virtualbox_mcp_servers` | Daftar server + metrik terakhir |
| `compare_servers` | Bandingkan beberapa server per dimensi |
| `get_blindspots` | Ambil blindspot + ide kontribusi |
| `recommend_for_client` | Rekomendasi berdasarkan client & kebutuhan |
| `status` | Umur data dan sumber metrik |

Server ini **tidak menjalankan VBoxManage**, tidak menyimpan kredensial, dan tidak mengubah VM. Ia hanya membaca indeks.

### Pasang di client

```json
{
  "mcpServers": {
    "awesome-virtualbox-mcp": {
      "command": "node",
      "args": ["/path/to/awesome-virtualbox-mcp/mcp/dist/index.js"]
    }
  }
}
```

Contoh spesifik: [`docs/clients/`](docs/clients/) dan [`mcp/README.md`](mcp/README.md). VS Code memakai key `servers`, bukan `mcpServers`. Antigravity memakai `mcp_config.json` dengan key `mcpServers`; Pi memakai `~/.pi/agent/mcp.json` atau `pi mcp add`. Agent juga bisa membaca ringkasan melalui [`llms.txt`](llms.txt) / [`llms-full.txt`](llms-full.txt).

### Sumber data

Metrik (star, fork, kontributor, commit 90 hari, release, tanggal push) diambil dari GitHub API pada **2026-11-30**. Jumlah tool diambil dari README masing-masing repo. Workflow [`refresh.yml`](.github/workflows/refresh.yml) memperbarui data tiap minggu via PR otomatis.

### Kontribusi

Lihat [`CONTRIBUTING.md`](CONTRIBUTING.md). Kontribusi paling berharga: koreksi blindspot, bukti e2e di host Windows, dan penambahan server baru yang benar-benar aktif.

---

## 🇬🇧 English

A neutral, community-maintained map of **VirtualBox MCP servers**: activity, feature coverage, blind spots, and client-specific recommendations. It ships with a small read-only MCP discovery server so agents can query the map directly.

- Start with the [decision table](#tldr--pilih-mana) above.
- Full comparison: [`docs/matrix.md`](docs/matrix.md).
- Known gaps: [`docs/blindspots.md`](docs/blindspots.md).
- Scoring method: [`docs/verdicts.md`](docs/verdicts.md).
- Developer profiles: [`docs/profiles.md`](docs/profiles.md).
- Agent-readable summary: [`llms.txt`](llms.txt) / [`llms-full.txt`](llms-full.txt).
- Ready-to-use external list submissions: [`prs/`](prs/).

The discovery server only reads [`data/servers.json`](data/servers.json). It never invokes `VBoxManage` and stores no credentials.

MIT licensed. Maintained by [@sandikodev](https://github.com/sandikodev).
