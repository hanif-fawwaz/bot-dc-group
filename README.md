# AetherBot — Discord Music Bot & Embedded App (PC / Android)

Aplikasi kontroler & *embedded* **Discord Music Bot** lintas platform berbasis **Tauri v2 + Rust** (`.exe` PC & `.apk` Android) sekaligus bot Python (`botV4.py` / `botV3.py`).

Antarmuka **v5 Audiophile Console** mengusung tema obsidian matte (`#0B0B0F`) dengan satu aksen amber studio (`#F5A623`), ikon kustom **Logo B (`Aether Orbit Disc`)**, serta animasi halus untuk PC dan HP.

---

## Struktur Folder

```text
.
├── app/                     # Aplikasi Tauri v2 + React (PC & Android)
│   ├── src/                 # UI v5 Audiophile Console (Search, Queue, Playlists, Equalizer, Setup Guide)
│   ├── src-tauri/           # Backend Rust (serenity Discord Gateway, ikon Logo B, proyek Android)
│   └── build-apk.ps1        # Skrip build APK Android hemat memori (toolchain di D:\)
├── design/
│   ├── AetherBot.figcraft   # File desain UI PC & HP v1–v5 (FigCraft)
│   └── logo/                # Master SVG konsep logo & ikon AetherBot (Logo B terpilih)
├── src/                     # Modul bersama bot Python (autoplay, playlist_manager, recommender, dll.)
├── lavalink/                # Konfigurasi & plugin Lavalink untuk botV4.py
├── playlists/               # Data playlist lokal (JSON)
├── legacy/                  # Arsip versi bot lama
├── botV4.py                 # Bot musik Discord edisi Lavalink
├── botV3.py                 # Bot musik Discord edisi yt-dlp / FFmpeg
├── requirements.txt         # Dependensi Python
└── .gitattributes           # Standarisasi line ending lintas platform
```

---

## Fitur Utama

### 1. Aplikasi AetherBot (`app/` — Tauri v2 + Rust)
- **Bot Engine Lokal:** Tombol **Start / Stop Bot** langsung dari UI (tersinkron dengan `get_bot_status` di backend Rust `serenity`).
- **Navigasi Responsif PC & HP:**
  - **PC:** Sidebar kiri dan panel **Now Playing** kanan terkunci rapi (`position: sticky`), tanpa scrollbar berlebih di panel pemutar. Klik lagu langsung memperbarui Hero Stage & panel Now Playing di tempat.
  - **HP (`≤ 820px`):** Bebas tab ganda di atas — navigasi utama di **5 lingkaran taskbar bawah** (`Home`, `Search`, `Queue`, `Playlists`, `Config`), sementara **Equalizer** dan **Setup Guide** tersedia sebagai ikon ringkas di header kanan.
- **Tab Search & Hyper Glass Dropdown:**
  - Klik tab **Search** tidak memaksa keyboard terbuka otomatis.
  - Saat mengetik kata kunci, **dropdown Hyper Glass** muncul tepat di bawah bar search dengan hasil terdekat tanpa menggantikan konten *Explore* di bawahnya (`Mixes for You`, `Sering Diputar`, `Top 10 YT Music` sample chart).
  - Saat *paste* link YouTube / YT Music asli, preview **thumbnail video asli** otomatis tampil (`i.ytimg.com`).
- **Kontrol Antrean Lengkap (`Queue`):**
  - **Duluan (`#1`)**, **Naik / Turun** urutan, **Shuffle**, **Clear All**, **Hapus** lagu satuan, penanda **`NEXT`**, serta klik lagu untuk langsung memutar & mengeluarkan dari antrean.
- **Manajemen Playlist (`Playlists`):**
  - Tambah lagu ke playlist dari tombol **`+ Playlist` (`FolderPlus`)**, buat playlist baru (dengan validasi input kosong), hapus playlist, dan **Play All** (dengan peringatan jika playlist kosong).
  - **Upload file audio lokal** (`.mp3`, `.wav`, `.flac`, `.m4a`, `.ogg`) dengan pembacaan durasi metadata.
  - **Custom foto cover playlist** (`JPG`/`PNG`/`WebP`) tersimpan lokal di perangkat (`localStorage`).
- **Cover Lagu Bersih & Indikator Aktif:**
  - Foto/cover tampil di seluruh halaman (Quick Picks, Search, Queue, Playlists, Hero Stage, Now Playing, dan Mini-Player) tanpa overlay menutupi gambar; lagu aktif ditandai border amber tipis + 3 bar equalizer kecil di sebelah judul.
- **Equalizer 6-Band & Setup Guide:**
  - Preset `Normal`, `Bassboost`, `Nightcore` + slider manual 60Hz–15kHz.
  - Panduan setup ringkas dengan tombol link langsung ke `https://discord.com/developers/applications`, tombol **Buka Bot Config**, dan **Start Bot**.

> **Status `app/` (Prototype v0.1.0):**
> - **Sudah nyata:** Seluruh UI v5 responsif PC/HP, Logo B, ikon Desktop/Android/iOS, koneksi Gateway bot Discord (`serenity`), kontrol antrean & playlist di UI, upload metadata audio lokal, serta preview thumbnail asli untuk link YouTube / YT Music.
> - **Masih sample / tahap berikutnya:** Katalog `Quick Picks` / `Mixes` / `Top 10` (menunggu integrasi YouTube Music API asli), sinkronisasi penuh manipulasi antrean ke Rust, streaming audio voice channel (`songbird`), serta Android *Foreground Service*.

### 2. Bot Python (`botV4.py` & `botV3.py`)
- Slash commands (`/play`, `/skip`, `/pause`, `/resume`, `/stop`, `/seek`, `/queue`, `/loop`, `/volume`, `/filter`, `/autoplay`, `/playlist`, `/recommend`).
- Token dibaca dari environment variable **`DISCORD_TOKEN`** (tidak pernah disimpan *hardcoded* di dalam kode).

---

## Cara Menjalankan

### Preview UI di Browser (PC & Mode HP)
```powershell
cd app
npm install
npm run dev
```
Buka `http://localhost:1420` di browser (tekan `F12` → `Ctrl+Shift+M` → `390 × 844` untuk mode HP).

### Build APK Android (`.apk`)
Pastikan `RUSTUP_HOME`, `CARGO_HOME`, `JAVA_HOME`, `ANDROID_HOME`, dan `NDK_HOME` sudah terpasang (sesuaikan path di `app/build-apk.ps1`):
```powershell
cd app
.\build-apk.ps1
```
Output APK:
`app/src-tauri/gen/android/app/build/outputs/apk/arm64/debug/app-arm64-debug.apk`

*(Catatan: APK yang sudah ter-build sebelumnya masih versi pra-v5; jalankan ulang `.\build-apk.ps1` jika ingin memaketkan tampilan v5 + Logo B terbaru.)*

### Build Desktop Windows (`.exe`)
Pastikan Visual Studio C++ Build Tools sudah terpasang:
```powershell
cd app
npm run tauri build
```

### Menjalankan Bot Python (`botV4.py` / `botV3.py`)
```powershell
$env:DISCORD_TOKEN="TOKEN_BOT_ANDA"
python botV4.py
```

---

## Keamanan
- Jangan pernah menulis token Discord langsung di dalam file Python/JS.
- Jika token pernah tercatat di riwayat commit lama, lakukan **Reset Token** di Discord Developer Portal.
