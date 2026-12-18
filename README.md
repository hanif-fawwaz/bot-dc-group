# AetherBot — Discord Music Bot & Embedded App (PC / Android)

Aplikasi kontroler & *embedded* **Discord Music Bot** lintas platform berbasis **Tauri v2 + Rust** (`.exe` PC & `.apk` Android) sekaligus bot Python (`botV4.py` / `botV3.py`).

---

## Struktur Folder

```text
.
├── app/                     # Aplikasi Tauri v2 + React (PC & Android)
│   ├── src/                 # UI responsif PC & HP (Liquid Glass, YT Music, Search Dropdown, Equalizer, Setup Guide)
│   ├── src-tauri/           # Backend Rust (serenity Discord Gateway + Tauri commands + Android project)
│   └── build-apk.ps1        # Skrip build APK Android hemat memori (mengarah ke D:\)
├── design/
│   └── AetherBot.figcraft   # File desain UI PC & HP (FigCraft)
├── src/                     # Modul bersama untuk bot Python (autoplay, playlist_manager, recommender, dll.)
├── lavalink/                # Konfigurasi & plugin Lavalink untuk botV4.py
├── playlists/               # Data playlist lokal (JSON)
├── legacy/                  # Arsip versi bot lama (bot.py, botV2.py, bot_versi_glowing.py)
├── botV4.py                 # Bot musik Discord edisi Lavalink
├── botV3.py                 # Bot musik Discord edisi yt-dlp / FFmpeg
└── requirements.txt         # Dependensi Python
```

---

## Fitur Utama

### 1. Aplikasi AetherBot (`app/` — Tauri v2 + Rust)
- **Embedded Bot Control:** Tombol **Start / Stop Bot** lokal langsung dari UI (sinkron dengan status `get_bot_status` di Rust).
- **UI Responsif PC & HP:**
  - **Liquid Glass Now Playing** layar penuh yang dapat diperkecil (`v` / `Escape`) menjadi **Mini-Player Bar** di bawah.
  - **Floating 5-Circle Taskbar** di HP (`Home`, `Search`, `Queue`, `Playlists`, `Bot Config`).
  - **Liquid Glass Search Dropdown** dengan saran lagu yang paling cocok saat mengetik atau *paste* link YouTube / YT Music / Spotify.
  - **Equalizer 6-Band** (`Normal`, `Bassboost`, `Nightcore`).
  - **Setup & Panduan** interaktif dari pembuatan token di Discord Developer Portal sampai bot online.
- **Konfigurasi Lokal Aman:** Token bot, nama server, dan voice channel disimpan secara lokal di perangkat.

> **Status `app/` (v0.1.0):** Koneksi Discord Gateway (`serenity`) dan seluruh UI sudah berjalan. Streaming audio langsung ke Voice Channel (`songbird`), pencarian YT Music API asli, dan Android *Foreground Service* dijadwalkan untuk tahap berikutnya.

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
Buka `http://localhost:1420` di browser (tekan `F12` → `Ctrl+Shift+M` untuk melihat tampilan HP `390 x 844`).

### Build APK Android (`.apk`)
Pastikan `RUSTUP_HOME`, `CARGO_HOME`, `JAVA_HOME`, `ANDROID_HOME`, dan `NDK_HOME` sudah terpasang (atau sesuaikan path di `app/build-apk.ps1`):
```powershell
cd app
.\build-apk.ps1
```
Output APK akan tersedia di:
`app/src-tauri/gen/android/app/build/outputs/apk/arm64/debug/app-arm64-debug.apk`

### Build Desktop Windows (`.exe`)
Pastikan Visual Studio C++ Build Tools sudah terpasang, lalu jalankan:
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
- Jika token pernah tercatat di riwayat lama, lakukan **Reset Token** di Discord Developer Portal.
