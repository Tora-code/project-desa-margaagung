#!/usr/bin/env python3
"""Generator diagram arsitektur + alur program untuk Project Desa MargaAgung.
Menghasilkan SVG (terang & gelap), HTML pembungkus, dan menyiapkan PNG via Edge.
Semua koordinat eksplisit supaya tidak ada tumpang tindih.
"""
from __future__ import annotations
import os, html, subprocess, sys

OUT = r"C:\Users\Sulthonu Tora Aulia\OneDrive\Dokumen\Project Desa MargaAgung\Dokumentasi"
os.makedirs(OUT, exist_ok=True)

THEMES = {
    "terang": dict(bg="#ffffff", grid="#e2e8f0", boxbg="#ffffff", title="#0f172a",
                   sub="#475569", boundary="#334155", legend="#334155", band="#0e7490",
                   font="'JetBrains Mono','Consolas',monospace"),
    "gelap": dict(bg="#020617", grid="#1e293b", boxbg="#0f172a", title="#e2e8f0",
                  sub="#94a3b8", boundary="#94a3b8", legend="#cbd5e1", band="#7dd3fc",
                  font="'JetBrains Mono','Consolas',monospace"),
}

KIND = {
    "terang": {
        "frontend": ("rgba(6,182,212,0.10)", "#0891b2"),
        "backend":  ("rgba(16,185,129,0.12)", "#059669"),
        "db":       ("rgba(139,92,246,0.12)", "#7c3aed"),
        "cloud":    ("rgba(245,158,11,0.14)", "#d97706"),
        "security": ("rgba(244,63,94,0.12)", "#e11d48"),
        "bus":      ("rgba(249,115,22,0.14)", "#ea580c"),
        "external": ("rgba(100,116,139,0.12)", "#475569"),
    },
    "gelap": {
        "frontend": ("rgba(8,51,68,0.40)", "#22d3ee"),
        "backend":  ("rgba(6,78,59,0.40)", "#34d399"),
        "db":       ("rgba(76,29,149,0.40)", "#a78bfa"),
        "cloud":    ("rgba(120,53,15,0.30)", "#fbbf24"),
        "security": ("rgba(136,19,55,0.40)", "#fb7185"),
        "bus":      ("rgba(251,146,60,0.30)", "#fb923c"),
        "external": ("rgba(30,41,59,0.50)", "#94a3b8"),
    },
}

def esc(s: str) -> str:
    return html.escape(s, quote=True)

def fit(text: str, w: float, base: float, minfs: float = 7.0) -> float:
    fs = base
    while fs > minfs and len(text) * fs * 0.60 > (w - 12):
        fs -= 0.5
    return fs

class Canvas:
    def __init__(self, w, h, theme):
        self.w, self.h, self.theme = w, h, theme
        self.T = THEMES[theme]
        self.K = KIND[theme]
        self.arrows, self.boxes, self.labels = [], [], []
        self.boxes_geo = []
        self.used_colors = {}

    # ---------- primitives ----------
    def _marker(self, color):
        mid = "arw" + color.replace("#", "")
        if mid not in self.used_colors:
            self.used_colors[mid] = color
        return f"url(#{mid})"

    def arrow(self, pts, kind="external", dash=False, both=False, label=None,
              lpos=None, curved=False, width=1.5):
        color = self.K[kind][1]
        m = self._marker(color)
        d = "M " + " L ".join(f"{x},{y}" for x, y in pts)
        if curved and len(pts) == 2:
            (x1, y1), (x2, y2) = pts
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2 - 26
            d = f"M {x1},{y1} Q {mx},{my} {x2},{y2}"
        dashattr = ' stroke-dasharray="5,4"' if dash else ""
        start = f' marker-start="{m}"' if both else ""
        self.arrows.append(
            f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}"'
            f'{dashattr}{start} marker-end="{m}"/>')
        if label:
            lx, ly = lpos if lpos else ((pts[0][0] + pts[-1][0]) / 2,
                                        (pts[0][1] + pts[-1][1]) / 2 - 5)
            self.labels.append(
                f'<text x="{lx}" y="{ly}" font-size="8" fill="{self.T["sub"]}" '
                f'font-family="{self.T["font"]}" text-anchor="middle">{esc(label)}</text>')

    def label(self, x, y, text, size=8, color=None, anchor="middle", weight="400", rot=None):
        c = color or self.T["sub"]
        extra = f' transform="rotate({rot} {x} {y})"' if rot else ""
        self.labels.append(
            f'<text x="{x}" y="{y}" font-size="{size}" fill="{c}" font-family="{self.T["font"]}" '
            f'text-anchor="{anchor}" font-weight="{weight}"{extra}>{esc(text)}</text>')

    def box(self, x, y, w, h, title, subs=(), kind="backend", rx=6, tfs=12, sfs=9, bold=False):
        fill, stroke = self.K[kind]
        self.boxes.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{self.T["boxbg"]}"/>')
        self.boxes.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" '
                          f'stroke="{stroke}" stroke-width="1.5"/>')
        n = len(subs)
        fs = fit(title, w, tfs, 8.5)
        ty = y + h / 2 + (0 if n == 0 else -((n - 1) * 13) / 2 - 2) + fs * 0.35
        self.labels.append(
            f'<text x="{x + w / 2}" y="{ty:.1f}" font-size="{fs:.1f}" fill="{self.T["title"]}" '
            f'font-family="{self.T["font"]}" text-anchor="middle" font-weight="600">{esc(title)}</text>')
        for i, s in enumerate(subs):
            sf = fit(s, w, sfs, 7)
            self.labels.append(
                f'<text x="{x + w / 2}" y="{ty + 14 + i * 13:.1f}" font-size="{sf:.1f}" '
                f'fill="{self.T["sub"]}" font-family="{self.T["font"]}" text-anchor="middle">{esc(s)}</text>')
        self.boxes_geo.append((x, y, w, h, title))

    def pill(self, x, y, w, h, text, kind="frontend"):
        fill, stroke = self.K[kind]
        self.boxes.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{h / 2}" fill="{self.T["boxbg"]}"/>')
        self.boxes.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{h / 2}" fill="{fill}" '
                          f'stroke="{stroke}" stroke-width="1.5"/>')
        fs = fit(text, w, 11, 8)
        self.labels.append(
            f'<text x="{x + w / 2}" y="{y + h / 2 + fs * 0.35:.1f}" font-size="{fs:.1f}" '
            f'fill="{self.T["title"]}" font-family="{self.T["font"]}" text-anchor="middle" '
            f'font-weight="600">{esc(text)}</text>')
        self.boxes_geo.append((x, y, w, h, text))

    def diamond(self, cx, cy, w, h, text, kind="backend"):
        fill, stroke = self.K[kind]
        pts = f"{cx},{cy - h / 2} {cx + w / 2},{cy} {cx},{cy + h / 2} {cx - w / 2},{cy}"
        self.boxes.append(f'<polygon points="{pts}" fill="{self.T["boxbg"]}"/>')
        self.boxes.append(f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>')
        fs = fit(text, w * 0.66, 11, 8)
        self.labels.append(
            f'<text x="{cx}" y="{cy + fs * 0.35:.1f}" font-size="{fs:.1f}" fill="{self.T["title"]}" '
            f'font-family="{self.T["font"]}" text-anchor="middle" font-weight="600">{esc(text)}</text>')
        self.boxes_geo.append((cx - w / 2, cy - h / 2, w, h, text))

    def boundary(self, x, y, w, h, title, kind="external", label_at="top"):
        color = self.K[kind][1]
        self.boxes.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="none" '
                          f'stroke="{color}" stroke-width="1.2" stroke-dasharray="7,5" opacity="0.85"/>')
        self.labels.append(
            f'<text x="{x + 14}" y="{y + 17}" font-size="9" fill="{color}" '
            f'font-family="{self.T["font"]}" letter-spacing="1.5" font-weight="700">{esc(title.upper())}</text>')

    def band(self, x, y, text):
        self.labels.append(
            f'<text x="{x}" y="{y}" font-size="9" fill="{self.T["band"]}" font-family="{self.T["font"]}" '
            f'letter-spacing="2.4" font-weight="700">{esc(text)}</text>')

    def legend(self, x, y, items):
        cx = x
        for name, kind in items:
            fill, stroke = self.K[kind]
            self.boxes.append(f'<rect x="{cx}" y="{y - 9}" width="11" height="11" rx="3" fill="{fill}" stroke="{stroke}" stroke-width="1.3"/>')
            self.labels.append(f'<text x="{cx + 17}" y="{y}" font-size="8.5" fill="{self.T["legend"]}" '
                               f'font-family="{self.T["font"]}">{esc(name)}</text>')
            cx += 17 + len(name) * 5.4 + 26

    # ---------- output ----------
    def svg(self):
        markers = "".join(
            f'<marker id="{mid}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" '
            f'markerHeight="6" orient="auto-start-reverse">'
            f'<path d="M 0 0 L 10 5 L 0 10 z" fill="{col}"/></marker>'
            for mid, col in self.used_colors.items())
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" '
                f'width="{self.w}" height="{self.h}" role="img">'
                f'<defs><pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse">'
                f'<path d="M 40 0 L 0 0 0 40" fill="none" stroke="{self.T["grid"]}" stroke-width="0.5"/>'
                f'</pattern>{markers}</defs>'
                f'<rect width="{self.w}" height="{self.h}" fill="{self.T["bg"]}"/>'
                f'<rect width="{self.w}" height="{self.h}" fill="url(#grid)"/>'
                + "".join(self.arrows) + "".join(self.boxes) + "".join(self.labels) + '</svg>')

    def check(self, name):
        bad = 0
        for i in range(len(self.boxes_geo)):
            x1, y1, w1, h1, t1 = self.boxes_geo[i]
            for j in range(i + 1, len(self.boxes_geo)):
                x2, y2, w2, h2, t2 = self.boxes_geo[j]
                if (x1 < x2 + w2 - 1 and x2 < x1 + w1 - 1 and y1 < y2 + h2 - 1 and y2 < y1 + h1 - 1):
                    print(f"  !! TUMPANG TINDIH di {name}: '{t1}' <-> '{t2}'")
                    bad += 1
        print(f"  cek {name}: {len(self.boxes_geo)} box, {bad} tumpang tindih")
        return bad


# =====================================================================
# DIAGRAM 1 — ARSITEKTUR SISTEM
# =====================================================================
def diagram_arsitektur(theme):
    c = Canvas(1440, 1160, theme)
    c.band(40, 44, "1 · KANAL PENGGUNA")
    c.box(60, 70, 280, 76, "Warga", ["WhatsApp · nomor bebas", "tidak pernah melihat menu admin"], "frontend")
    c.box(380, 70, 300, 76, "Petugas Desa", ["nomor terdaftar di admin_wa.csv", "menu admin 7 pilihan"], "frontend")

    c.band(40, 180, "2 · JEMBATAN WHATSAPP")
    c.box(60, 196, 620, 80, "Jembatan WhatsApp (Node)", ["port 3001 · sesi QR tersimpan di profil",
                                                          "tiap pesan masuk ditandai [WA:<nomor>]"], "bus")

    c.band(40, 306, "3 · INTI APLIKASI")
    c.boundary(60, 320, 780, 330, "Hermes Agent Gateway — profil surat-desa", "backend")
    c.box(80, 368, 165, 96, "Router Pesan", ["penanda [WA:…]", "→ Mode Warga/Admin"], "backend", tfs=11)
    c.box(262, 368, 165, 96, "Agent Loop", ["LLM ↔ tool calling", "sesi per nomor WA"], "backend", tfs=11)
    c.box(444, 368, 165, 96, "Hook pre_llm_call", ["persona_inject.py", "SOUL.md → konteks"], "backend", tfs=11)
    c.box(626, 368, 165, 96, "Penjadwal Cron", ["2 job tanpa LLM", "5 menit · 09.00"], "backend", tfs=11)
    c.box(80, 500, 330, 76, "SOUL.md", ["menu 15 warga / 7 petugas", "larangan bocor nama file & kode status"], "backend")
    c.box(440, 500, 380, 76, "Kanal Keluar", ["hermes send -t whatsapp:<nomor>", "lampiran lewat baris MEDIA:<file>"], "backend")

    c.band(900, 232, "4 · PENYEDIA MODEL")
    c.boundary(900, 250, 480, 390, "Di luar komputer desa", "cloud")
    c.box(920, 290, 440, 86, "9router Proxy", ["localhost:20128 · chat_completions", "meneruskan prompt ke model"], "cloud")
    c.box(920, 402, 440, 86, "Model DeepSeek", ["ezkielyna/deepseek-v4.1-flash", "provider: custom:9router"], "cloud")
    c.box(920, 512, 440, 108, "Catatan Implementasi", ["proxy membuang system prompt ≥ ~2.000 char",
                                                       "→ identitas disuntik lewat hook,", "ke pesan user bukan system prompt"], "security", tfs=11)

    c.band(40, 700, "5 · LAPISAN ALAT (POWERSHELL)")
    c.band(740, 700, "6 · LAPISAN DATA (CSV)")
    c.boundary(60, 736, 600, 340, "Dipanggil lewat terminal", "external")
    c.box(80, 850, 270, 52, "cari_warga.ps1", ["6 status: NAMA_COCOK … KEMBAR"], "external")
    c.box(370, 850, 270, 52, "cek_admin.ps1", ["gerbang Mode Admin (nomor)"], "external")
    c.box(80, 918, 270, 52, "status_surat.ps1", ["setujui · tunda · siap · ambil"], "external")
    c.box(370, 918, 270, 52, "siapkan_kirim + kabari_warga", ["salin ke _kirim · kirim WA"], "external")
    c.box(80, 986, 270, 52, "kabari_antrean + ringkasan pagi", ["notif 3 baris · cek PII"], "external")
    c.box(370, 986, 270, 52, "koreksi · masukan · bangun db", ["antrean NIK · anonim · Excel→CSV"], "external")

    c.boundary(740, 736, 660, 340, "Folder proyek · OneDrive", "db")
    c.box(760, 850, 290, 46, "database_kk.csv", ["4.500 warga · jangan diedit manual"], "db")
    c.box(1065, 850, 315, 46, "admin_wa.csv", ["nomor petugas · kolom aktif = 1"], "db")
    c.box(760, 906, 290, 46, "antrean_surat.csv", ["jantung sistem: status + file draf"], "db")
    c.box(1065, 906, 315, 46, "antrean_ambil.csv", ["menunggu diambil + tanggal siap"], "db")
    c.box(760, 962, 290, 46, "antrean_koreksi.csv", ["usulan perbaikan NIK"], "db")
    c.box(1065, 962, 315, 46, "ratings · masukan_warga", ["penilaian 1–10 · masukan anonim"], "db")
    c.box(760, 1018, 290, 46, "Template-surat/ 12 .docx", ["blanko resmi · kop tetap"], "db")
    c.box(1065, 1018, 315, 46, "_backup/ · _kirim/ · _arsip/", ["backup bertanggal · salinan kirim"], "db")

    # alur
    c.arrow([(200, 146), (200, 196)], "frontend")
    c.arrow([(530, 146), (530, 196)], "frontend")
    c.arrow([(440, 276), (440, 320)], "bus", label="pesan masuk", lpos=(492, 302))
    c.arrow([(520, 320), (520, 276)], "backend", label="balasan", lpos=(566, 300))
    c.arrow([(840, 336), (898, 336)], "cloud", label="prompt", lpos=(870, 326))
    c.arrow([(898, 360), (840, 360)], "backend")
    c.arrow([(1140, 376), (1140, 402)], "cloud", label="forward", lpos=(1176, 393))
    c.arrow([(360, 650), (360, 800)], "external", label="jalankan skrip", lpos=(406, 730))
    c.arrow([(440, 800), (440, 650)], "backend", label="JSON hasil", lpos=(486, 730))
    c.arrow([(662, 930), (736, 930)], "db", label="baca / tulis CSV", lpos=(699, 918))

    c.label(880, 44, "Keterangan warna ada di bagian bawah halaman", 8, anchor="start")
    c.legend(60, 1120, [("Kanal / pengguna", "frontend"), ("Inti aplikasi", "backend"),
                        ("Data warga", "db"), ("Penyedia model", "cloud"),
                        ("Jembatan WhatsApp", "bus"), ("Skrip alat", "external"),
                        ("Pengaman & catatan", "security")])
    return c


# =====================================================================
# DIAGRAM 2 — ALUR PROGRAM WARGA
# =====================================================================
def diagram_alur_warga(theme):
    c = Canvas(1100, 1580, theme)
    c.pill(430, 40, 180, 40, "Warga kirim pesan", "frontend")
    c.box(330, 100, 380, 72, "Menu Warga — 15 pilihan", ["dikirim sesuai peran pengirim",
                                                          "0 / menu / halo → kirim ulang"], "frontend")
    c.diamond(520, 240, 210, 86, "Pilih nomor?", "backend")
    c.box(790, 200, 270, 90, "13 · 14 · 15", ["13 cek status (SR-…)",
                                              "14 arahkan ke petugas", "15 masukan anonim"], "frontend", tfs=11)

    c.box(330, 310, 380, 72, "Minta NAMA LENGKAP + NIK", ["satu balasan sekaligus",
                                                          "jangan minta alamat dulu"], "backend")
    c.box(330, 410, 380, 72, "cari_warga.ps1 -nik -nama", ["baca baris STATUS pertama",
                                                           "(tambah -tahun bila NIK tak ada)"], "external")
    c.diamond(520, 548, 210, 90, "STATUS?", "backend")

    c.box(790, 500, 270, 64, "NAMA_COCOK", ["data database dipakai", "→ lanjut isi surat"], "backend", tfs=11)
    c.box(790, 576, 270, 64, "COCOK_SATU", ["catat_koreksi.ps1", "pakai NIK ketikan warga"], "security", tfs=11)
    c.box(790, 652, 270, 64, "NIK_TIDAK_ADA / NIK_BUKAN_16", ["minta ulang atau tanya tahun", "ulangi cari_warga.ps1"], "external", tfs=10)
    c.box(790, 728, 270, 64, "NAMA_TIDAK_COCOK · KEMBAR", ["TIDAK_COCOK juga di sini", "STOP — surat tidak dibuat"], "security", tfs=10)
    c.box(790, 804, 270, 64, "NIK_DB_BUKAN_16", ["catat_koreksi.ps1 + STOP", "NIK di Excel cuma 15 digit"], "security", tfs=11)
    c.pill(790, 884, 270, 38, "Selesai tanpa surat", "security")

    c.box(330, 620, 380, 72, "Tanya no HP + keperluan surat", ["data lain sudah dari database"], "backend")
    c.box(330, 716, 380, 72, "Pilih 1 dari 12 template .docx", ["kop & tata letak resmi desa"], "db")
    c.box(330, 812, 380, 72, "Susun draf → minta KONFIRMASI", ["warga balas KONFIRMASI / revisi"], "backend")
    c.diamond(520, 942, 210, 86, "KONFIRMASI?", "backend")
    c.box(30, 906, 270, 80, "Revisi", ["perbaiki bagian yang", "disebut warga, ulangi draf"], "frontend", tfs=11)

    c.box(330, 1010, 380, 72, "Tulis baris antrean_surat.csv", ["ID: SR-YYYYMMDD-XXX",
                                                                "backup _backup/ otomatis"], "db")
    c.box(330, 1106, 380, 72, "kabari_antrean_admin.ps1", ["notif 3 baris ke petugas",
                                                           "tanpa NIK / alamat / isi surat"], "external")
    c.box(330, 1202, 380, 60, "Balas ID surat ke warga", ["dipakai untuk cek status (menu 13)"], "frontend")
    c.box(330, 1286, 380, 60, "Minta rating 1–10 → ratings.csv", ["satu penilaian per surat"], "db")
    c.box(330, 1370, 380, 72, "Tanya masukan → catat_masukan.ps1", ["masukan_warga.csv · ANONIM",
                                                                    "tanpa nama & nomor HP"], "db")
    c.pill(430, 1470, 180, 40, "Selesai", "backend")

    # panah spine
    c.arrow([(520, 80), (520, 100)], "frontend")
    c.arrow([(520, 172), (520, 197)], "backend")
    c.arrow([(330, 620), (330, 568)], "backend")
    c.arrow([(520, 283), (520, 310)], "backend", label="1–12", lpos=(556, 300))
    c.arrow([(520, 382), (520, 410)], "backend")
    c.arrow([(520, 482), (520, 503)], "backend")
    c.arrow([(520, 593), (520, 620)], "backend", label="data sah", lpos=(568, 610))
    c.arrow([(520, 692), (520, 716)], "backend")
    c.arrow([(520, 788), (520, 812)], "backend")
    c.arrow([(520, 884), (520, 899)], "backend")
    c.arrow([(520, 985), (520, 1010)], "backend", label="KONFIRMASI", lpos=(586, 1000))
    c.arrow([(520, 1082), (520, 1106)], "external")
    c.arrow([(520, 1178), (520, 1202)], "frontend")
    c.arrow([(520, 1262), (520, 1286)], "db")
    c.arrow([(520, 1346), (520, 1370)], "db")
    c.arrow([(520, 1442), (520, 1470)], "backend")

    # cabang kanan — bus sebaran status
    c.arrow([(625, 240), (788, 240)], "frontend", label="13/14/15", lpos=(706, 230))
    c.arrow([(625, 548), (740, 548)], "backend")
    c.arrow([(740, 532), (740, 836)], "backend")
    for y in (532, 608, 684, 760, 836):
        c.arrow([(740, y), (788, y)], "backend")
    # COCOK_SATU / NAMA_COCOK melanjutkan ke langkah berikutnya
    c.label(408, 552, "lanjut bila NAMA_COCOK", 8, anchor="end")
    c.label(408, 564, "atau COCOK_SATU", 8, anchor="end")
    # dua jalur berhenti menuju pill
    c.arrow([(790, 760), (770, 760), (770, 903), (788, 903)], "security")
    c.arrow([(925, 868), (925, 882)], "security")
    # NIK_TIDAK_ADA / NIK_BUKAN_16 → ulangi cari_warga.ps1
    c.arrow([(1060, 684), (1074, 684), (1074, 446), (712, 446)], "external")
    c.label(1080, 566, "ulangi", 8, rot=-90)
    # revisi
    c.arrow([(415, 942), (302, 942)], "frontend", label="mau diubah", lpos=(358, 932))
    c.arrow([(165, 906), (165, 848), (326, 848)], "frontend")

    c.legend(30, 1548, [("Langkah bot", "backend"), ("Interaksi WhatsApp", "frontend"),
                        ("Berkas data", "db"), ("Skrip PowerShell", "external"),
                        ("Pengaman / berhenti", "security")])
    return c


# =====================================================================
# DIAGRAM 3 — ALUR PETUGAS + SIKLUS STATUS
# =====================================================================
def diagram_alur_petugas(theme):
    c = Canvas(1200, 960, theme)
    c.boundary(40, 60, 420, 560, "Alur masuk & identifikasi", "backend")
    c.pill(150, 96, 200, 40, "Pesan masuk WhatsApp", "frontend")
    c.box(60, 166, 380, 76, "cek_admin.ps1 -Nomor -Ringkas", ["nomor diambil dari penanda [WA:…],",
                                                               "bukan dari nama tampilan"], "external")
    c.diamond(250, 300, 220, 92, "ADMIN?", "backend")
    c.box(60, 388, 380, 68, "Bukan admin → Mode Warga", ["menu 15; permintaan admin ditolak"], "security", tfs=11)
    c.box(60, 486, 380, 76, "Menu Admin — 7 pilihan", ["hanya nomor aktif di admin_wa.csv"], "frontend")

    c.boundary(480, 60, 680, 560, "Aksi menu → skrip yang dijalankan", "external")
    rows = [
        ("1 · Antrean menunggu", ["siapkan_kirim.ps1 -Status MENUNGGU", "→ dokumen dikirim lewat MEDIA: (maks 3)"]),
        ("2 · Setujui surat", ["status_surat.ps1 -Aksi setujui -Nomor", "atau -Aksi tunda bila belum bisa"]),
        ("3 · Kabari warga siap diambil", ["status_surat.ps1 -Aksi siap -Tanggal", "+ kabari_warga.ps1 (WA ke warga)"]),
        ("4 · Antrean pengambilan", ["baca antrean_ambil.csv: belum diambil"]),
        ("5 · Rekap hari ini", ["dashboard_admin.ps1: jumlah per status"]),
        ("6 · Cari data warga", ["cari_warga.ps1 -nik -nama (satu warga saja)"]),
        ("7 · Masukan warga", ["lihat_masukan.ps1 -Maks 5 · tanpa nama"]),
    ]
    y = 100
    for i, (t, s) in enumerate(rows):
        c.box(500, y, 640, 60, t, s, "bus", tfs=11)
        y += 72
    c.arrow([(440, 300), (498, 300)], "backend", label="ADMIN", lpos=(468, 290))
    c.arrow([(250, 346), (250, 386)], "security", label="bukan", lpos=(288, 372))
    c.arrow([(250, 136), (250, 164)], "frontend", label="pesan", lpos=(280, 154))
    c.arrow([(250, 242), (250, 253)], "external")
    c.arrow([(250, 456), (250, 484)], "frontend")
    c.arrow([(440, 524), (498, 524)], "frontend", label="pilih angka", lpos=(468, 512))

    c.boundary(40, 656, 1120, 238, "Siklus status surat — kolom status di antrean_surat.csv", "cloud")
    st = [("menunggu", ["baru masuk dari bot"]),
          ("sudah disetujui", ["-Aksi setujui / tunda"]),
          ("siap diambil", ["-Aksi siap -Tanggal", "warga sudah dikabari"]),
          ("sudah diambil", ["-Aksi ambil"])]
    x = 80
    for i, (t, s) in enumerate(st):
        c.box(x, 716, 235, 74, t, s, "cloud", tfs=11)
        if i < 3:
            c.arrow([(x + 237, 753), (x + 273, 753)], "cloud")
        x += 275
    c.label(80, 812, "tunda = status tetap \"sudah disetujui\"; warga BELUM dikabari sampai tanggal pasti", 8.5,
            color=KIND[theme]["security"][1], anchor="start")
    c.box(80, 828, 1040, 50, "Penjadwal tanpa LLM",
          ["kabari_antrean_admin.ps1 tiap 5 menit · ringkasan_antrean_pagi.ps1 tiap 09.00 → langsung kirim WA ke petugas"],
          "external", tfs=11, sfs=8.5)

    c.legend(40, 928, [("Langkah bot", "backend"), ("Interaksi WhatsApp", "frontend"),
                       ("Aksi menu admin", "bus"),
                       ("Status surat", "cloud"), ("Penolakan / berhenti", "security")])
    return c


# =====================================================================
def build(theme):
    d1 = diagram_arsitektur(theme)
    d2 = diagram_alur_warga(theme)
    d3 = diagram_alur_petugas(theme)
    bad = sum(c.check(n) for n, c in [("01-arsitektur", d1), ("02-alur-warga", d2), ("03-alur-petugas", d3)])

    tag = theme
    files = {}
    for name, cv in [("01-arsitektur", d1), ("02-alur-warga", d2), ("03-alur-petugas", d3)]:
        p = os.path.join(OUT, f"{name}-{tag}.svg")
        with open(p, "w", encoding="utf-8") as f:
            f.write(cv.svg())
        files[name] = p

    T = THEMES[theme]
    sections = [
        ("01 · Arsitektur Sistem", "Enam lapisan: kanal WhatsApp warga/petugas, jembatan Node, inti Hermes Agent, penyedia model, lapisan alat PowerShell, dan lapisan data CSV.", d1),
        ("02 · Alur Program — Sisi Warga", "Satu pengajuan surat dari sapaan sampai penilaian. Semua cabang STATUS dari cari_warga.ps1 digambar, termasuk jalur berhenti.", d2),
        ("03 · Alur Program — Sisi Petugas", "Identifikasi nomor petugas, tujuh aksi menu beserta skripnya, dan siklus status surat.", d3),
    ]
    body = []
    for title, desc, cv in sections:
        body.append(f"""
    <section class="block">
      <div class="block-head"><h2>{esc(title)}</h2><p>{esc(desc)}</p></div>
      <div class="diagram">{cv.svg()}</div>
    </section>""")

    dark = theme == "gelap"
    page_bg = "#020617" if dark else "#f1f5f9"
    card_bg = "#0b1220" if dark else "#ffffff"
    txt = "#e2e8f0" if dark else "#0f172a"
    muted = "#94a3b8" if dark else "#475569"
    border = "#1e293b" if dark else "#e2e8f0"
    html_doc = f"""<!DOCTYPE html>
<html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Arsitektur &amp; Alur Program — Layanan Surat Desa Marga Agung</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600;700&display=swap" rel="stylesheet">
<style>
  :root {{ color-scheme: {'dark' if dark else 'light'}; }}
  * {{ box-sizing: border-box; }}
  body {{ margin:0; padding:34px 20px 60px; background:{page_bg}; color:{txt};
         font-family:{T['font']}; }}
  .wrap {{ max-width:1500px; margin:0 auto; }}
  header {{ margin-bottom:26px; }}
  .dot {{ width:9px; height:9px; border-radius:50%; background:#22c55e; display:inline-block;
          margin-right:9px; animation:pulse 2s ease-in-out infinite; }}
  @keyframes pulse {{ 0%,100% {{ opacity:1; box-shadow:0 0 0 0 rgba(34,197,94,.45); }}
                      50% {{ opacity:.55; box-shadow:0 0 0 7px rgba(34,197,94,0); }} }}
  h1 {{ font-size:21px; margin:0 0 6px; letter-spacing:-.2px; }}
  header p {{ margin:0; color:{muted}; font-size:12px; }}
  .block {{ background:{card_bg}; border:1px solid {border}; border-radius:12px;
            padding:18px 18px 10px; margin-bottom:22px; }}
  .block-head h2 {{ font-size:14px; margin:0 0 5px; letter-spacing:.3px; }}
  .block-head p {{ margin:0 0 14px; color:{muted}; font-size:11px; max-width:90ch; line-height:1.5; }}
  .diagram svg {{ width:100%; height:auto; display:block; border-radius:8px; }}
  .cards {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(320px,1fr)); gap:16px; }}
  .card {{ background:{card_bg}; border:1px solid {border}; border-radius:10px; padding:16px 18px; }}
  .card h3 {{ font-size:12px; margin:0 0 10px; display:flex; align-items:center; gap:8px; }}
  .card ul {{ margin:0; padding:0; list-style:none; }}
  .card li {{ font-size:11px; color:{muted}; line-height:1.75; }}
  .cd {{ width:8px; height:8px; border-radius:50%; display:inline-block; }}
  .cyan {{ background:#22d3ee; }} .emerald {{ background:#34d399; }}
  .violet {{ background:#a78bfa; }} .amber {{ background:#fbbf24; }}
  .rose {{ background:#fb7185; }} .slate {{ background:#94a3b8; }}
  footer {{ margin-top:26px; color:{muted}; font-size:10.5px; line-height:1.7; }}
  @media print {{
    body {{ background:#fff; color:#0f172a; padding:0; }}
    .block, .card {{ background:#fff; border-color:#cbd5e1; break-inside:avoid; }}
    .diagram svg {{ border:1px solid #cbd5e1; }}
  }}
</style></head>
<body><div class="wrap">
<header>
  <h1><span class="dot"></span>Arsitektur &amp; Alur Program — Layanan Surat Desa Marga Agung</h1>
  <p>Bot WhatsApp persuratan desa · Hermes Agent profil <code>surat-desa</code> · basis data CSV · dibuat dari kode dan konfigurasi proyek yang berjalan.</p>
</header>
{''.join(body)}
<div class="cards">
  <div class="card"><h3><span class="cd cyan"></span>Batas kepercayaan</h3><ul>
    <li>• Identitas admin hanya dari penanda <code>[WA:nomor]</code> + <code>cek_admin.ps1</code></li>
    <li>• Nama tampilan WhatsApp tidak pernah dipercaya</li>
    <li>• Warga tidak pernah dikirimi dokumen surat</li>
    <li>• Notifikasi petugas tanpa NIK, alamat, keperluan, isi surat</li>
    <li>• Bot tidak pernah mengubah <code>database_kk.csv</code> dari chat</li>
  </ul></div>
  <div class="card"><h3><span class="cd emerald"></span>Rangkaian eksekusi</h3><ul>
    <li>• Pesan masuk → jembatan Node (port 3001) → gateway</li>
    <li>• Hook <code>pre_llm_call</code> menyuntik identitas dari SOUL.md</li>
    <li>• Agent loop memilih skrip PowerShell sebagai alat</li>
    <li>• Skrip menulis CSV dan mengembalikan JSON</li>
    <li>• Balasan keluar lewat <code>hermes send</code> / jembatan</li>
  </ul></div>
  <div class="card"><h3><span class="cd amber"></span>Proses di luar LLM</h3><ul>
    <li>• Notifikasi antrean tiap 5 menit (<code>no_agent</code>)</li>
    <li>• Ringkasan pagi tiap 09.00 WIB</li>
    <li>• Auto-push ke GitHub privat dengan pemindai NIK/HP</li>
    <li>• Backup CSV bertanggal sebelum setiap perubahan status</li>
    <li>• <code>bangun_database.py</code>: Excel PRODESKEL → CSV, data meragukan dikarantina</li>
  </ul></div>
</div>
<footer>
  Sumber: folder <code>Project Desa MargaAgung</code> (skrip <code>.ps1</code>, <code>bangun_database.py</code>,
  <code>SOUL.md</code>, <code>config.yaml</code>, <code>cron/jobs.json</code>) — dibaca langsung, bukan asumsi.<br>
  Versi tampilan: {tag} · versi SVG tunggal ada di folder <code>Dokumentasi</code> yang sama.
</footer>
</div></body></html>"""
    hp = os.path.join(OUT, f"DIAGRAM-ARSITEKTUR-DAN-ALUR-{tag}.html")
    with open(hp, "w", encoding="utf-8") as f:
        f.write(html_doc)
    return files, hp, bad


if __name__ == "__main__":
    total_bad = 0
    for th in ("terang", "gelap"):
        print(f"tema {th}:")
        files, hp, bad = build(th)
        total_bad += bad
        print("  ->", hp)
        for k, v in files.items():
            print("     ", os.path.basename(v))
    print("total tumpang tindih:", total_bad)
