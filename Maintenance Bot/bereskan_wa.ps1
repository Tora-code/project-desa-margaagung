# Bereskan Layanan WhatsApp - Layanan Surat Desa Marga Agung
# Klik dua kali "Bereskan WhatsApp.bat" untuk menjalankan file ini.
#
# Yang dilakukan:
#   1) cek apakah ada jembatan WhatsApp (bridge) yang nyangkut
#   2) restart layanan gateway; kalau masih belum tersambung, matikan bridge nyangkut lalu restart sekali lagi
#   3) tunggu sampai tersambung, lalu tampilkan hasilnya
#
# CATATAN: file ini TIDAK menyentuh data warga, antrean surat, atau template.

$ErrorActionPreference = 'Continue'

$hermes = "$env:LOCALAPPDATA\hermes\hermes-agent\.hermes\bin\hermes"
$health = "http://127.0.0.1:3001/health"
$profil = "surat-desa"

function Tulis($t) { Write-Host $t }

function Ambil-Status {
    try { (Invoke-RestMethod -Uri $health -TimeoutSec 5).status } catch { $null }
}

function Cari-Bridge {
    $proc = Get-CimInstance Win32_Process -Filter "name='node.exe'" |
        Where-Object { $_.CommandLine -like '*whatsapp-bridge*' } |
        Select-Object -First 1
    if ($proc) { $proc.ProcessId } else { $null }
}

Tulis ""
Tulis "=================================================="
Tulis "  BERESKAN LAYANAN WHATSAPP DESA MARGA AGUNG"
Tulis "=================================================="
Tulis ""

# --- 1. Cek keadaan awal -------------------------------------------------
Tulis "1. Memeriksa keadaan layanan..."
$pidBridge = Cari-Bridge
$statusAwal = Ambil-Status

if ($statusAwal -eq 'connected') {
    Tulis "   Layanan WhatsApp SEDANG NORMAL (tersambung)."
    Tulis ""
    Tulis "   Kalau pesan warga tetap tidak dibalas, kirim pesan 'halo' dari HP"
    Tulis "   ke nomor desa dulu. Kalau masih diam, tutup jendela ini lalu jalankan"
    Tulis "   'Bereskan WhatsApp.bat' sekali lagi (mode paksa)."
    if ($pidBridge) { Tulis "   (jembatan aktif: PID $pidBridge)" }
    Tulis ""
    Tulis "Tekan Enter untuk menutup."
    Read-Host
    exit 0
}

if ($pidBridge) { Tulis "   Ada jembatan WhatsApp (PID $pidBridge)." } else { Tulis "   Tidak ada jembatan WhatsApp." }
Tulis "   Status layanan sekarang: belum tersambung."
Tulis ""

# --- 2. Restart layanan --------------------------------------------------
Tulis "2. Menyalakan ulang layanan... (mohon tunggu, jangan ditutup)"
& $hermes -p $profil gateway restart 2>&1 | Out-Null
Start-Sleep -Seconds 45
Tulis "   Selesai."
Tulis ""

# --- 3. Kalau masih belum tersambung, matikan jembatan nyangkut ----------
if ((Ambil-Status) -ne 'connected') {
    if ($pidBridge) {
        Tulis "3. Masih belum tersambung. Mematikan jembatan lama (PID $pidBridge)..."
        Stop-Process -Id $pidBridge -Force -ErrorAction SilentlyContinue
        Start-Sleep -Seconds 4
        Tulis "   Menyalakan ulang layanan sekali lagi... (mohon tunggu)"
        & $hermes -p $profil gateway restart 2>&1 | Out-Null
        Start-Sleep -Seconds 45
        Tulis "   Selesai."
    } else {
        Tulis "3. Masih belum tersambung, tapi tidak ada jembatan lama yang perlu dimatikan."
    }
    Tulis ""
}

# --- 4. Hasil akhir ------------------------------------------------------
Tulis "4. Hasil akhir:"
$statusAkhir = Ambil-Status
if ($statusAkhir -eq 'connected') {
    Tulis "   BERHASIL - Layanan WhatsApp sudah tersambung dan siap dipakai."
    Tulis "   Silakan tes dengan mengirim 'halo' dari HP ke nomor desa."
} elseif ($statusAkhir) {
    Tulis "   BELUM BERHASIL - Status layanan: $statusAkhir."
    Tulis "   Coba jalankan file ini sekali lagi. Kalau tetap belum, hubungi petugas."
} else {
    Tulis "   BELUM BERHASIL - Layanan belum menjawab."
    Tulis "   Coba jalankan file ini sekali lagi. Kalau tetap belum, hubungi petugas."
}
Tulis ""
Tulis "Tekan Enter untuk menutup."
Read-Host
