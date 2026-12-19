# Maintenance Bot — Layanan Surat Desa Marga Agung

Folder ini untuk membereskan layanan WhatsApp kalau tiba-tiba **tidak membalas** pesan warga.

## Cara pakai

Klik dua kali: **`Bereskan WhatsApp.bat`**

Lalu ikuti saja tulisan di layar. Prosesnya sekitar 1,5 menit — **jangan ditutup** di tengah jalan.
Di akhir muncul keterangan **BERHASIL** atau **BELUM BERHASIL**.

Setelah selesai, tes dengan mengirim `halo` dari HP ke nomor WhatsApp desa.

## Kapan dipakai

- Warga kirim pesan, bot tidak membalas sama sekali
- Baru selesai restart / update komputer, lalu WA diam
- Setelah mati lampu atau komputer tertutup sendiri

## Kalau BELUM BERHASIL

Jalankan `Bereskan WhatsApp.bat` sekali lagi. Kalau masih belum juga, hubungi petugas teknis.

## Isi folder

| File | Fungsi |
|---|---|
| `Bereskan WhatsApp.bat` | yang diklik dua kali |
| `bereskan_wa.ps1` | perintahnya |
| `BACA-INI.md` | catatan ini |

## Aman

File di folder ini **hanya** menyalakan ulang layanan WhatsApp. Tidak menyentuh database warga, antrean surat, template, atau data rating/masukan.
