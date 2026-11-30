# Profil developer → pilihan default

Pemetaan ini membantu memilih berdasarkan **kebiasaan kerja**, bukan sekadar jumlah star. Selalu cek [`matrix.md`](matrix.md) dan [`blindspots.md`](blindspots.md) sebelum memutuskan.

| Profil developer | Default | Alternatif | Kenapa | Kapan jangan dipakai |
|---|---|---|---|---|
| **Pragmatis Windows, ingin langsung jalan** | [`chryaner/mcp-virtualbox`](https://github.com/chryaner/mcp-virtualbox) | [`Rishaad-AWN/mcp-virtualbox`](https://github.com/Rishaad-AWN/mcp-virtualbox) | Paling teruji, ada e2e CI dan bukti host Windows 11 + VBox 7.2. | Shared folder guest Windows masih bermasalah; butuh USB tablet untuk mouse presisi. |
| **Ingin tool paling banyak & kontrol serial** | [`Rishaad-AWN/mcp-virtualbox`](https://github.com/Rishaad-AWN/mcp-virtualbox) | `mb85/mcp-virtualbox` | 54 tools, serial console, GUI macro, `VBOX_READONLY`, preset client paling lengkap. | Repo sangat baru; beban schema besar untuk client tanpa lazy tool loading. |
| **Security-first / lab forensik** | [`danielharderpi-png/mcp-virtualbox`](https://github.com/danielharderpi-png/mcp-virtualbox) | `bryanjbelanger/desktop-hypervisor-mcp` | Annotasi MCP, redaksi kredensial, rate limit, PCAP/memory dump, validasi flag injection. | Tidak ada global read-only switch; ada bias provisioning Kali. |
| **Hemat token / suka registry** | [`bryanjbelanger/desktop-hypervisor-mcp`](https://github.com/bryanjbelanger/desktop-hypervisor-mcp) | `chryaner/mcp-virtualbox` | 9 tools, capability-based, ada di MCP Registry, `.mcpb`. | Tidak ada interaksi GUI screenshot→klik→ketik. |
| **Satu server untuk banyak hypervisor** | [`sandraschi/virtualization-mcp`](https://github.com/sandraschi/virtualization-mcp) | `bryanjbelanger/desktop-hypervisor-mcp` | VirtualBox + Hyper-V + VMware + Proxmox + libvirt + Docker + noVNC + webapp. | Python 3.12/FastMCP berat; bus factor 2; bukan vision loop. |
| **Developer Vagrant** | [`usemanusai/Virtualbox-mcp-server`](https://github.com/usemanusai/Virtualbox-mcp-server) | — | 38 tools, observabilitas dan sinkronisasi file, memang dibuat untuk Vagrant. | Wajib Vagrant 2.3+; stale; lisensi tidak jelas. |
| **Linux low-level, suka Main API** | [`fajaryoedha/vbox-mcp`](https://github.com/fajaryoedha/vbox-mcp) | — | `vboxapi` langsung, scancode bekerja di boot screen, screenshot bisa crop/zoom. | XPCOM/Linux-oriented; pin `mcp` 1.x karena protokol baru memecah handshake. |
| **Semua-dalam-satu Windows (VM + browser)** | [`nonoskygt/TCLLM`](https://github.com/nonoskygt/TCLLM) | — | REST + MCP + panel web + Playwright proxy + watchdog + auto-config agent. | Windows-only, docs Spanyol, scheduled task + API key + profil browser persisten. |
| **Hanya butuh inventory VM** | [`carterlasalle/system_information_mcp`](https://github.com/carterlasalle/system_information_mcp) | mini-MCP repo ini | Ringan dan read-only. | Tidak bisa start/stop/screenshot VM. |

## Hubungan dengan lapisan host

Server-server di atas mengontrol **guest VM**. Jika agent Anda juga perlu mengklik desktop Windows host, membuka aplikasi, atau membaca UI tree, itu adalah lapisan terpisah (misalnya Windows-MCP). Kombinasi yang umum:

```text
Windows-MCP (host Windows)  +  chryaner/Rishaad (guest VM)
```

Jangan mengganti salah satu dengan yang lain; keduanya menjawab pertanyaan berbeda.

## Cara berkontribusi sesuai profil Anda

- Anda pakai host Windows 11 + VBox 7.2.x? Tambahkan hasil smoke test ke issue `Report breakage` atau PR koreksi blindspot.
- Anda pakai Linux/XPCOM? Uji `fajaryoedha/vbox-mcp` dengan protokol MCP terbaru dan laporkan hasilnya.
- Anda peduli keamanan? Bantu buat threat model untuk `vboxwebsrv` anonim dan redaksi kredensial.
- Anda pakai Vagrant? Jaga entri `usemanusai` tetap akurat atau ajukan status archived bila memang sudah tidak aktif.
