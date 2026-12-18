"""
autoplay.py - Sistem Autoplay untuk Discord Music Bot
=====================================================

CARA KERJA:
1. Saat queue habis & autoplay aktif, ambil "related videos" dari YouTube
2. Gunakan yt-dlp untuk scrape video related dari video terakhir
3. Filter agar tidak memutar lagu yang sama dua kali

DEPENDENSI:
- yt-dlp (sudah ada di bot utama)

CARA PAKAI DI main_bot.py:
    from autoplay import AutoplayManager
    autoplay = AutoplayManager()

    # Di play_next(), sebelum return saat queue kosong:
    if autoplay.is_enabled(guild.id):
        next_query = await autoplay.get_related(last_song_url)
        if next_query:
            await queue.put(next_query)
"""

import yt_dlp
import random


# ─────────────────────────────────────────────
# KONFIGURASI YT-DLP UNTUK SCRAPE RELATED VIDEO
# ─────────────────────────────────────────────
# Opsi ini khusus untuk mengambil metadata playlist/related,
# BUKAN untuk streaming audio — jadi tidak perlu format audio.
RELATED_YDL_OPTIONS = {
    'quiet': True,
    'no_warnings': True,
    'extract_flat': True,       # Ambil daftar saja, jangan extract audio URL
    'noplaylist': False,        # Izinkan playlist agar bisa baca "entries"
    'force_ipv4': True,
}


class AutoplayManager:
    """
    Manajer Autoplay per-guild (per-server Discord).

    Atribut:
        _enabled  : dict { guild_id -> bool }
                    Menyimpan status autoplay tiap server
        _history  : dict { guild_id -> set(url) }
                    Menyimpan URL yang sudah pernah diputar
                    agar tidak diputar ulang selama sesi autoplay
    """

    def __init__(self):
        # Status aktif/nonaktif per guild
        self._enabled: dict[int, bool] = {}

        # Riwayat URL yang sudah diputar per guild
        # Digunakan untuk menghindari lagu duplikat
        self._history: dict[int, set] = {}

    # ──────────────────────────────────────
    # TOGGLE: aktifkan / nonaktifkan autoplay
    # ──────────────────────────────────────
    def toggle(self, guild_id: int) -> bool:
        """
        Toggle autoplay ON/OFF untuk sebuah guild.
        Mengembalikan status BARU (True = ON, False = OFF).
        """
        current = self._enabled.get(guild_id, False)
        self._enabled[guild_id] = not current

        # Reset history saat autoplay diaktifkan kembali
        if not current:  # jika sebelumnya OFF, sekarang ON
            self._history[guild_id] = set()

        return self._enabled[guild_id]

    def is_enabled(self, guild_id: int) -> bool:
        """Cek apakah autoplay aktif untuk guild tertentu."""
        return self._enabled.get(guild_id, False)

    def disable(self, guild_id: int):
        """Paksa nonaktifkan autoplay (dipanggil saat /stop)."""
        self._enabled[guild_id] = False

    # ──────────────────────────────────────────────────
    # CORE: Ambil video related dari URL lagu terakhir
    # ──────────────────────────────────────────────────
    async def get_related(self, guild_id: int, last_url: str) -> str | None:
        """
        Ambil URL lagu related dari video YouTube terakhir.

        Parameter:
            guild_id  : ID server Discord (untuk tracking history)
            last_url  : URL video YouTube yang baru saja selesai

        Return:
            URL string lagu berikutnya, atau None jika gagal.

        PENJELASAN TEKNIS:
        - YouTube menyediakan "related videos" di halaman setiap video
        - yt-dlp bisa mengakses ini via URL: ytsearch:<judul> atau
          langsung dari halaman video (dengan sedikit trick)
        - Kita ambil judul video terakhir → cari 5 video serupa →
          pilih satu yang belum pernah diputar (cek _history)
        """

        # Inisialisasi history untuk guild ini jika belum ada
        if guild_id not in self._history:
            self._history[guild_id] = set()

        try:
            # ── Langkah 1: Ambil judul dari video terakhir ──
            # Kita butuh judul untuk membuat query pencarian
            with yt_dlp.YoutubeDL({'quiet': True, 'no_warnings': True}) as ydl:
                info = ydl.extract_info(last_url, download=False)
                title = info.get('title', '')
                channel = info.get('uploader', '')

            if not title:
                return None

            print(f"🔍 Autoplay: Mencari lagu related untuk '{title}'")

            # ── Langkah 2: Cari 10 video serupa via ytsearch ──
            # Format query: "judul artis" agar hasil relevan
            # Kita ambil 10 agar ada pilihan setelah filter history
            search_query = f"ytsearch10:{title} {channel}"

            with yt_dlp.YoutubeDL(RELATED_YDL_OPTIONS) as ydl:
                results = ydl.extract_info(search_query, download=False)
                entries = results.get('entries', [])

            if not entries:
                return None

            # ── Langkah 3: Filter video yang sudah pernah diputar ──
            # Kita skip index 0 karena biasanya itu video yang sama
            candidates = []
            for entry in entries[1:]:  # Skip hasil pertama (kemungkinan sama)
                url = entry.get('url') or entry.get('webpage_url') or \
                      f"https://www.youtube.com/watch?v={entry.get('id', '')}"
                if url and url not in self._history[guild_id]:
                    candidates.append(url)

            if not candidates:
                print("⚠️ Autoplay: Semua kandidat sudah diputar, reset history")
                self._history[guild_id].clear()  # Reset jika semua sudah diputar
                candidates = [
                    f"https://www.youtube.com/watch?v={e.get('id')}"
                    for e in entries[1:]
                    if e.get('id')
                ]

            if not candidates:
                return None

            # ── Langkah 4: Pilih secara acak dari kandidat ──
            # Random agar tidak terlalu predictable
            chosen = random.choice(candidates)
            self._history[guild_id].add(chosen)  # Catat ke history

            print(f"✅ Autoplay: Memilih → {chosen}")
            return chosen

        except Exception as e:
            print(f"❌ Autoplay error: {e}")
            return None

    def clear_history(self, guild_id: int):
        """Reset history autoplay untuk guild (dipanggil manual jika perlu)."""
        self._history[guild_id] = set()