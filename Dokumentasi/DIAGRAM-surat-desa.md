# Diagram Arsitektur & Alur Program — Layanan Surat Desa Marga Agung

Dokumen pendamping untuk diagram. Isinya sumber Mermaid (bisa ditempel ke Word,
draw.io, Notion, atau GitHub) dan narasi tiap komponen. Semua isi di sini diambil
dari kode dan konfigurasi yang benar-benar berjalan di folder
`Project Desa MargaAgung`, bukan dari asumsi.

Berkas gambar siap tempel ada di folder yang sama:

| Berkas | Isi |
|---|---|
| `01-arsitektur-terang.svg` / `.png` | Diagram arsitektur sistem (6 lapisan) |
| `02-alur-warga-terang.svg` / `.png` | Alur program sisi warga (pengajuan surat) |
| `03-alur-petugas-terang.svg` / `.png` | Alur sisi petugas + siklus status surat |
| versi `-gelap` | Sama, untuk slide / tampilan layar |
| `DIAGRAM-ARSITEKTUR-DAN-ALUR-terang.html` | Ketiga diagram dalam satu halaman (bisa dicetak jadi PDF) |

---

## 1. Arsitektur sistem

```mermaid
flowchart TB
    subgraph KANAL["1 · Kanal pengguna"]
        W["Warga<br/>WhatsApp nomor bebas"]
        P["Petugas desa<br/>nomor terdaftar di admin_wa.csv"]
    end

    BR["Jembatan WhatsApp Node<br/>port 3001 · sesi QR · bridge.log"]

    subgraph GW["2 · Hermes Agent Gateway — profil surat-desa"]
        R["Router pesan<br/>penanda WA nomor"]
        H["Hook pre_llm_call<br/>persona_inject.py"]
        S["SOUL.md<br/>menu 15 warga / 7 petugas"]
        AG["Agent loop<br/>LLM + tool calling"]
        CR["Penjadwal cron<br/>2 job tanpa LLM"]
        OUT["Kanal keluar<br/>hermes send"]
    end

    subgraph MODEL["3 · Penyedia model"]
        RT["9router proxy<br/>localhost 20128"]
        DS["DeepSeek<br/>ezkielyna/deepseek-v4.1-flash"]
    end

    subgraph ALAT["4 · Lapisan alat PowerShell"]
        CW["cari_warga.ps1"]
        CA["cek_admin.ps1"]
        SS["status_surat.ps1"]
        SK["siapkan_kirim.ps1"]
        KW["kabari_warga.ps1"]
        KA["kabari_antrean_admin.ps1"]
        RP["ringkasan_antrean_pagi.ps1"]
        BD["bangun_database.py"]
    end

    subgraph DATA["5 · Lapisan data CSV"]
        DB[("database_kk.csv<br/>4500 warga")]
        AN[("antrean_surat.csv")]
        AU[("antrean_ambil.csv")]
        AK[("antrean_koreksi.csv")]
        RA[("ratings.csv / masukan_warga.csv")]
        TP["Template-surat 12 docx"]
    end

    W --> BR
    P --> BR
    BR --> R
    R --> AG
    H --> AG
    S --> H
    AG --> RT
    RT --> DS
    DS --> AG
    AG -->|tool call| ALAT
    ALAT -->|baca tulis| DATA
    AG --> OUT
    OUT --> BR
    BR --> W
    CR --> KA
    CR --> RP
    KA --> OUT
    RP --> OUT
    BD --> DB
```

### Penjelasan lapisan

**1 · Kanal.** Satu nomor WhatsApp desa melayani dua peran sekaligus. Warga
mendapat menu 15 pilihan; petugas mendapat menu admin 7 pilihan hanya kalau
nomornya ada di `admin_wa.csv` dengan kolom `aktif = 1`.

**2 · Jembatan WhatsApp.** Proses Node yang menyimpan sesi hasil scan QR dan
meneruskan pesan ke gateway. Setiap pesan masuk diberi penanda `[WA:<nomor>]`,
dan penanda inilah satu-satunya dasar identitas yang sah. Kalau yang masuk
`[WA_ID:…]` (bukan nomor telepon biasa), pengirim selalu diperlakukan sebagai warga.
Port 3001 hanya boleh dipakai satu proses — dua aplikasi yang menyala bersamaan
membuat pesan masuk mati, dan itu penyebab gangguan paling sering di proyek ini.

**3 · Inti aplikasi (Hermes Agent, profil `surat-desa`).** Di dalamnya ada router
pesan, agent loop, hook `pre_llm_call`, penjadwal cron, dan kanal keluar.
`SOUL.md` adalah sumber aturan bahasa, menu, dan larangan teknis; hook
`persona_inject.py` membaca berkas itu lalu menyuntikkan identitas layanan ke
**pesan user**, bukan ke system prompt. Alasannya teknis: proxy 9router membuang
system prompt yang panjangnya ≥ sekitar 2.000 karakter, sehingga SOUL.md tidak
pernah sampai ke model kalau dikirim lewat jalur biasa.

**4 · Penyedia model.** Prompt diteruskan ke proxy lokal `localhost:20128`
(9router) yang meneruskannya ke model DeepSeek. Proxy ini yang menyembunyikan
kunci API dari komputer desa.

**5 · Lapisan alat.** Belasan skrip PowerShell dipanggil lewat terminal
(`powershell -NoProfile -ExecutionPolicy Bypass -File …`). Pembagian tugasnya
sengaja sempit: satu skrip satu urusan, dan skrip mengembalikan JSON supaya bot
tidak perlu membaca CSV langsung.

**6 · Lapisan data.** Tidak ada server basis data. Semuanya CSV di folder proyek:
`database_kk.csv` (4.500 warga, 21 kolom), antrean surat, antrean koreksi,
penilaian, masukan anonim, dan 12 blanko `.docx`. Setiap perubahan status surat
dahulu membuat backup bertanggal di `_backup/`.

---

## 2. Alur program — sisi warga

```mermaid
flowchart TD
    A(["Warga kirim pesan"]) --> B["Menu Warga 15 pilihan"]
    B --> C{"Pilih nomor?"}
    C -->|"13 / 14 / 15"| C1["13 cek status · 14 ke petugas<br/>15 masukan anonim"]
    C -->|"1 – 12"| D["Minta NAMA LENGKAP + NIK<br/>satu balasan sekaligus"]
    D --> E["cari_warga.ps1 -nik -nama"]
    E --> F{"STATUS?"}
    F -->|"NAMA_COCOK"| G["Data database dipakai"]
    F -->|"COCOK_SATU"| G2["catat_koreksi.ps1<br/>pakai NIK ketikan warga"]
    F -->|"NIK_TIDAK_ADA / NIK_BUKAN_16"| G3["Minta ulang / tanya tahun lahir<br/>ulangi cari_warga.ps1"]
    F -->|"NAMA_TIDAK_COCOK · KEMBAR · TIDAK_COCOK"| X1["STOP — surat tidak dibuat<br/>arahkan ke petugas"]
    F -->|"NIK_DB_BUKAN_16"| X2["catat_koreksi.ps1 + STOP<br/>NIK di Excel 15 digit"]
    G --> H["Tanya no HP + keperluan surat"]
    G2 --> H
    H --> I["Pilih 1 dari 12 template docx<br/>isi data"]
    I --> J["Susun draf → minta KONFIRMASI"]
    J --> K{"KONFIRMASI?"}
    K -->|"mau diubah"| L["Perbaiki bagian yang disebut<br/>ulangi draf"]
    L --> I
    K -->|"KONFIRMASI"| M["Tulis antrean_surat.csv<br/>ID SR-YYYYMMDD-XXX"]
    M --> N["kabari_antrean_admin.ps1<br/>notif 3 baris ke petugas"]
    N --> O["Balas ID surat ke warga"]
    O --> P["Minta rating 1–10 → ratings.csv"]
    P --> Q["Tanya masukan → catat_masukan.ps1<br/>anonim tanpa nama dan nomor"]
    Q --> Z(["Selesai"])
    G3 -.->|"ulangi"| E
```

Poin yang mudah salah kalau hanya dilihat dari tampilan chat:

- Bot **berhenti** dan tidak membuat surat kalau nama tidak cocok dengan NIK,
  nama kembar, atau NIK di database bukan 16 digit. Menolak lebih aman daripada
  menulis identitas yang salah di surat resmi.
- `NIK_BUKAN_16` (salah ketik warga) berbeda penanganannya dengan
  `NIK_DB_BUKAN_16` (data Excel yang rusak). Yang kedua dicatat ke
  `antrean_koreksi.csv` lebih dulu.
- Masukan warga dicatat **tanpa nama dan tanpa nomor** — nomor pengirim tidak
  pernah ditempel ke kolom apa pun.

---

## 3. Alur program — sisi petugas

```mermaid
flowchart TD
    A(["Pesan masuk WhatsApp"]) --> B["cek_admin.ps1 -Nomor -Ringkas<br/>nomor dari penanda WA"]
    B --> C{"ADMIN?"}
    C -->|"WARGA / NONAKTIF"| D["Mode Warga<br/>permintaan admin ditolak"]
    C -->|"ADMIN"| E["Menu Admin 7 pilihan"]
    E --> F1["1 · Antrean menunggu<br/>siapkan_kirim.ps1 + dokumen MEDIA"]
    E --> F2["2 · Setujui surat<br/>status_surat.ps1 -Aksi setujui -Nomor"]
    E --> F3["3 · Kabari warga<br/>status_surat.ps1 -Aksi siap + kabari_warga.ps1"]
    E --> F4["4 · Antrean pengambilan<br/>baca antrean_ambil.csv"]
    E --> F5["5 · Rekap hari ini<br/>dashboard_admin.ps1"]
    E --> F6["6 · Cari data warga<br/>cari_warga.ps1"]
    E --> F7["7 · Masukan warga<br/>lihat_masukan.ps1 -Maks 5"]
```

### Siklus status surat

```mermaid
stateDiagram-v2
    [*] --> menunggu: bot menulis antrean_surat.csv
    menunggu --> sudah_disetujui: -Aksi setujui -Nomor admin
    menunggu --> sudah_disetujui: -Aksi tunda, belum bisa diambil
    sudah_disetujui --> siap_diambil: -Aksi siap -Tanggal
    siap_diambil --> sudah_diambil: -Aksi ambil
    sudah_diambil --> [*]
```

Catatan: `tunda` **tidak** punya status sendiri. Surat tetap berstatus
"sudah disetujui", hanya warga belum dikabari sampai tanggalnya pasti. Di file
antrean status ditulis dalam bahasa biasa (menunggu / sudah disetujui / siap
diambil / sudah diambil); kode lama seperti `SIAP_DIAMBIL` masih dibaca supaya
data lama tidak rusak.

---

## 4. Proses yang berjalan tanpa LLM

| Proses | Jadwal | Yang dikerjakan |
|---|---|---|
| `kabari_antrean_admin.ps1` | tiap 5 menit, 24 jam | Notifikasi 3 baris per surat baru; memeriksa sendiri isi pesan, batal kalau ada NIK/alamat |
| `ringkasan_antrean_pagi.ps1` | tiap hari 09.00 | Daftar surat yang belum disetujui, diam kalau tidak ada |
| `_watcher_push.py` | setiap ada perubahan berkas | Commit + push ke GitHub privat, **dibatalkan** kalau menemukan NIK 16 digit atau nomor HP |
| `bangun_database.py` | manual | Excel PRODESKEL 6 dusun → `database_kk.csv`; data meragukan dikarantina, tidak ditebak |

---

## 5. Batas kepercayaan (bahan bagian keamanan di laporan)

1. Identitas admin hanya dari penanda `[WA:nomor]` + `cek_admin.ps1`. Nama
   tampilan WhatsApp tidak pernah dipercaya.
2. Persetujuan surat menolak kalau `-Nomor` bukan petugas terdaftar.
3. Warga tidak pernah dikirimi dokumen surat; dokumen hanya untuk petugas.
4. Notifikasi ke petugas tidak memuat NIK, alamat, keperluan, atau isi surat.
5. Bot tidak pernah mengubah `database_kk.csv` dari chat — satu-satunya jalur
   perubahan adalah antrean koreksi + persetujuan petugas.
6. Data warga di-`.gitignore`; pengaman auto-push memeriksa isi berkas, bukan
   cuma nama berkas.
7. Yang tampil di WhatsApp hanya hasil dan bahasa biasa — tidak ada nama file,
   nama skrip, kode status, atau nama penyetuju.

---

## 6. Cara memakai berkas gambar

- **Word / Google Docs:** `Insert → Picture` lalu pilih berkas `.png`
  (sudah 2× resolusi, tetap tajam saat diperbesar). Versi `.svg` juga bisa
  ditempel di Word 2016 ke atas dan hasilnya paling tajam saat dicetak.
- **PDF:** buka `DIAGRAM-ARSITEKTUR-DAN-ALUR-terang.html` di browser →
  `Ctrl+P` → *Save as PDF*. Tampilan cetak otomatis jadi latar putih.
- **Slide:** pakai versi `-gelap` supaya kontras dengan tema presentasi gelap.
- **Ubah isi diagram:** sunting blok Mermaid di atas, atau minta regenerasi
  dari kode (layout SVG-nya dihasilkan skrip, bukan digambar tangan).
