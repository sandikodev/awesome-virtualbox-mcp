# Contributing

Terima kasih. Proyek ini hanya berguna kalau datanya segar dan netral.

## Yang paling dibutuhkan

1. **Koreksi data** — star/commit/push yang sudah basi, tool count yang berubah, lisensi yang salah.
2. **Bukti verifikasi** — hasil smoke test di host Windows/Linux dengan versi VirtualBox tertentu.
3. **Blindspot baru** — kegagalan, limitation, atau konflik client yang belum tercatat.
4. **Server baru** — pastikan benar-benar MCP server dengan repo publik.

## Menambah server

Buka issue `Add server` atau PR yang menyunting:

- `data/servers.json` — tambahkan objek di dalam array `servers`.
- `docs/matrix.md` dan `docs/blindspots.md` — akan di-generate ulang oleh workflow, tapi boleh Anda update manual.

field wajib: `id`, `name`, `repo`, `description`, `stars`, `pushedAt`, `language`, `transport`, `os`, `features`, `blindspots`, `bestFor`, `lastChecked`.

Jangan menebak angka. Jika tidak bisa diverifikasi, pakai `null`.

## Rubrik penilaian

| Dimensi | Bobot | Cara ukur |
|---|---:|---|
| Activity | 25% | commit 90 hari, release, tanggal push, respons issue |
| Coverage | 25% | tool × domain (lifecycle, screen, input, guest, network, snapshot) |
| Verified | 20% | ada CI/e2e, ada bukti di Windows host |
| Safety | 15% | read-only mode, annotasi MCP, redaksi kredensial |
| Portability | 10% | OS, runtime, dukungan client |
| Docs | 5% | multibahasa + snippet per client |

Skor dimuat di `docs/verdicts.md` dengan tanggal. **Jangan** menulis "terbaik" tanpa konteks — selalu sebut "untuk kebutuhan apa".

## Aturan PR

- Satu PR = satu perubahan jelas.
- Sertakan sumber (URL commit, release, README) untuk angka yang Anda ubah.
- Jangan memasukkan kredensial, token, atau path privat.
- Untuk perubahan metrik otomatis, biarkan workflow yang membuat PR.
- PR akan ditinjau oleh `@sandikodev` (lihat `CODEOWNERS`).

## Menjalankan lokal

```bash
cd mcp
npm install
npm run build
npm test
```

Lalu daftarkan `mcp/dist/index.js` ke client MCP Anda.

## Kode etik

Bersikap hormat, kutip sumber dengan akurat, dan utamakan kualitas daripada kuantitas.
