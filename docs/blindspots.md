# Blindspot & celah kontribusi

Dokumen ini sengaja memuat hal-hal yang **tidak** terdapat di README upstream atau baru diketahui saat survey 2026-11-30.

## Per server

### sandraschi/virtualization-mcp
- Python 3.12+ dan FastMCP adalah beban instalasi terberat di daftar ini.
- VirtualBox hanya salah satu backend; tidak ada *vision loop* klik/ketik.
- Dua kontributor saja menyumbang 137 commit/90 hari → bus factor rendah.

### chryaner/mcp-virtualbox
- Shared folder pada guest Windows tercatat **gagal** di README-nya sendiri.
- Belum ada switch `VBOX_READONLY`; pengamanan harus dilakukan di sisi client.
- Mouse absolut presisi butuh USB tablet untuk VM yang dibuat di luar `vm_create`.

### Rishaad-AWN/mcp-virtualbox
- Sangat baru (Nov 2026), 0 star, belum ada bukti CI/e2e publik.
- 54 tools → beban schema besar; perlu lazy/deferred tool exposure di client.
- Satu kontributor.

### mb85/mcp-virtualbox
- Tidak ada commit sejak 24 Jul 2026.
- Lisensi `NOASSERTION` → perlu klarifikasi sebelum adopsi produksi.
- Masih berbagi lineage dengan chryaner.

### danielharderpi-png/mcp-virtualbox
- Belum punya release tag.
- Ada bias provisioning Kali Linux agent VM.
- Mengandalkan annotasi MCP, bukan read-only global switch.

### bryanjbelanger/desktop-hypervisor-mcp
- Tanpa screenshot→klik→ketik; operasi tertentu lewat `execute_command`.
- Tidak ada commit sejak 16 Aug 2026 meski 8 release.

### usemanusai/Virtualbox-mcp-server
- Wajib Vagrant 2.3+, jadi tidak cocok untuk VM existing di luar Vagrant.
- Lisensi tidak tercantum.
- Stale sejak Feb 2026.

### axcel-blade/VirtualBox-MCP
- Dokumentasi sangat tipis; jumlah tools pastinya tidak jelas.
- Tidak ada mode read-only dan belum ada release.

### fajaryoedha/vbox-mcp
- Berorientasi Linux/XPCOM; host Windows belum terdokumentasi.
- Mem-`pin` `mcp` 1.x karena protokol `2026-07-28` memecah handshake Claude Code.
- Sangat baru, satu kontributor.

### nonoskygt/TCLLM
- Windows-only dan dokumentasi berbahasa Spanyol.
- Installer membuat scheduled task, API key, dan profil browser persisten → permukaan kepercayaan lebih besar.
- 7 release tapi 0 star komunitas.

### carterlasalle/system_information_mcp
- Hanya inventory/deteksi, bukan kontrol VM.
- Satu commit dalam 90 hari.

## Blindspot lintas ekosistem

1. **Tidak ada server resmi Oracle.** Semua proyek komunitas dan hampir semuanya bus factor 1.
2. **Host vs guest kabur.** Mayoritas server mengontrol guest via VBoxManage, bukan desktop host Windows. Pemetaan ini harus eksplisit agar agent tidak salah memilih.
3. **`vboxwebsrv` untuk mouse** sering dijalankan dengan `websrvauthlibrary null` → autentikasi anonim pada port 18083. Perlu threat model.
4. **Kredensial guest** di beberapa server dikirim sebagai argumen `VBoxManage guestcontrol` → berisiko muncul di log/error.
5. **Drift protokol MCP.** Revisi `2026-07-28` sudah memecah sebagian client; `fajaryoedha` terpaksa pin 1.x.
6. **Jumlah tool ≠ cakupan.** 54 tools belum terverifikasi; 9 tools tapi ada di registry dan hemat token.
7. **Path Windows & lokalisasi.** Backslash di JSON (`C:\\...`) dan docs non-Inggris masih sering jadi sumber error.
8. **Link rot.** `violet-05/xiaozhi-butler-` tercantum di direktori Glama tetapi sudah 404 pada 2026-11-30.

## Ide kontribusi

- Tambahkan matrix e2e reproduksibel untuk host Windows 11 + VBox 7.2.x.
- Uji kompatibilitas tiap server terhadap MCP protokol `2026-07-28`.
- Buatkan skrip deteksi `vboxwebsrv` yang berjalan tanpa auth anonim.
- Terjemahkan README TCLLM ke Inggris/Indonesia.
- Klaim/perbarui entri Glama yang sudah mati.
