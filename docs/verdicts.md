# Verdict (heuristik, bukan benchmark)

Skor di bawah ini adalah **pendekatan** untuk membantu memilih, bukan pengukuran laboratorium. Toleransi ±5 poin. Bobot: Activity 25 · Coverage 25 · Verified 20 · Safety 15 · Portability 10 · Docs 5.

| Server | Act | Cov | Ver | Safe | Port | Docs | Total | Kelas |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| chryaner/mcp-virtualbox | 22 | 22 | 20 | 8 | 9 | 5 | **86** | A |
| sandraschi/virtualization-mcp | 25 | 21 | 16 | 8 | 8 | 5 | **83** | A |
| Rishaad-AWN/mcp-virtualbox | 12 | 25 | 10 | 13 | 10 | 5 | **75** | B |
| danielharderpi-png/mcp-virtualbox | 14 | 18 | 12 | 15 | 8 | 4 | **71** | B |
| nonoskygt/TCLLM | 18 | 23 | 12 | 7 | 4 | 3 | **67** | B |
| mb85/mcp-virtualbox | 6 | 20 | 10 | 13 | 10 | 4 | **63** | C |
| bryanjbelanger/desktop-hypervisor-mcp | 5 | 12 | 12 | 8 | 10 | 5 | **52** | C |
| axcel-blade/VirtualBox-MCP | 10 | 12 | 6 | 6 | 7 | 2 | **43** | C |
| carterlasalle/system_information_mcp | 8 | 3 | 6 | 15 | 8 | 3 | **43** | C |
| fajaryoedha/vbox-mcp | 8 | 14 | 6 | 6 | 5 | 3 | **42** | C |
| usemanusai/Virtualbox-mcp-server | 4 | 14 | 6 | 6 | 6 | 4 | **40** | C |

## Cara membaca

- **A** — layak jadi default untuk mayoritas pengguna.
- **B** — kuat di satu dimensi, tapi ada trade-off jelas.
- **C** — masih bisa dipakai untuk kebutuhan sempit; periksa blindspot dulu.

Tiga kesimpulan yang paling sering salah paham:

1. **Paling aktif ≠ paling lengkap.** `sandraschi` menang activity, `Rishaad-AWN` menang jumlah tool.
2. **Paling banyak tool ≠ paling teruji.** `chryaner` menang verified lewat e2e CI dan uji manual Windows.
3. **Paling aman ≠ paling populer.** `danielharderpi-png` menang safety berkat annotasi + redaksi kredensial, tapi star-nya 0.

Perbarui skor ini saat workflow `refresh.yml` mengubah metrik. Sertakan tanggal di setiap perubahan.
