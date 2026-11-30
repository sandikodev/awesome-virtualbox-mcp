# OpenCode

Tambahkan ke `opencode.json` (global `~/.config/opencode/opencode.json` atau proyek):

```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "servers": {
      "awesome-vbox": {
        "type": "local",
        "command": ["node", "C:/mcp/awesome-virtualbox-mcp/mcp/dist/index.js"],
        "environment": {}
      }
    }
  }
}
```

Cek koneksi:

```bash
opencode mcp list
```

Pada OpenCode V2, tool diberi nama `<server>_<tool>`, misalnya `awesome-vbox_status`. Secara default server masuk **Code Mode**, jadi tool dipanggil lewat `tools.awesome_vbox.status(...)`. Tambahkan `"codemode": false` pada entri server jika ingin tool langsung terlihat sebagai deklarasi native.

Untuk server lama yang sudah bermasalah dengan handshake revisi baru, tambahkan `"protocol": "legacy"`. Untuk server ini, `"protocol": "auto"` (default) sudah cukup.

Catatan: Windows path di JSON boleh memakai `/` atau `\\`. Jangan memakai `\` tunggal.
