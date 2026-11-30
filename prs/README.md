# Paket PR eksternal

Folder ini berisi siaran pers/entri yang siap dipakai setelah repo `sandikodev/awesome-virtualbox-mcp` publik dan auth GitHub sudah beralih ke `sandikodev`.

Urutan:

1. [`mcpHQ-entry.json`](mcpHQ-entry.json) — sisipkan di **tengah** array `data/servers.json` mcpHQ, lalu jalankan `npm run validate && npm run generate && npm run check-generated`.
2. [`tensorblock-entry.md`](tensorblock-entry.md) — tambahkan baris ke `docs/developer-productivity--utilities.md`.
3. [`punkpeye-entry.md`](punkpeye-entry.md) — tambahkan ke bagian *Aggregators*/README setelah ada backlink Glama.
4. Tambahkan pointer di `sandikodev/awesome-mcp-servers`.

Jangan kirim PR dari akun `amalshalih`; repo tujuan dan author harus konsisten dengan identitas `sandikodev`.
