"""
recommender.py - Sistem Rekomendasi Musik
==========================================

CARA KERJA:
1. Rekam histori lagu yang diputar tiap user (max 50 lagu terakhir)
2. Saat user minta rekomendasi, analisis pola:
   - Artis yang paling sering diputar
   - Genre/tag yang muncul dari metadata yt-dlp
3. Cari lagu serupa menggunakan ytsearch

STRATEGI REKOMENDASI:
- Berbasis artis    : "ytsearch5: {top_artist} songs"
- Berbasis genre    : "ytsearch5: best {genre} music"
- Berbasis similaritas judul: pakai tag dari yt-dlp

CARA PAKAI:
    from recommender import MusicRecommender
    rec = MusicRecommender()

    # Catat lagu yang diputar
    rec.record_play(guild_id, user_id, track_info)

    # Minta rekomendasi untuk user
    suggestions = await rec.get_recommendations(guild_id, user_id, count=5)
    # suggestions = [{"title": ..., "url": ..., "reason": ...}, ...]
"""

import yt_dlp
import random
from collections import Counter
from datetime import datetime


# ─────────────────────────────────────────────────────
# BERAPA BANYAK HISTORI YANG DISIMPAN PER USER
# Lebih banyak = rekomendasi lebih akurat, tapi lebih berat di memory
# ─────────────────────────────────────────────────────
MAX_HISTORY_PER_USER = 50

YDL_SEARCH_OPTIONS = {
    'quiet': True,
    'no_warnings': True,
    'extract_flat': True,
    'noplaylist': False,
    'force_ipv4': True,
}


class MusicRecommender:
    """
    Sistem rekomendasi berbasis histori play per-user.

    Struktur _history:
        {
          guild_id: {
            user_id: [
              {
                "title": "...",
                "url": "...",
                "uploader": "...",   ← nama artis/channel
                "tags": [...],       ← tag genre dari YouTube
                "played_at": "..."
              },
              ...
            ]
          }
        }
    """

    def __init__(self):
        # Histori per guild, per user
        self._history: dict[int, dict[int, list]] = {}

    # ─────────────────────────────────────────────────
    # RECORD: Catat lagu yang diputar
    # ─────────────────────────────────────────────────

    def record_play(self, guild_id: int, user_id: int, track_info: dict):
        """
        Catat satu lagu yang diputar ke histori user.

        Dipanggil dari play_next() di bot utama setiap kali
        lagu baru mulai diputar.

        track_info: dict dari yt-dlp (info['title'], info['uploader'], dll)
        """
        # Inisialisasi struktur jika belum ada
        if guild_id not in self._history:
            self._history[guild_id] = {}
        if user_id not in self._history[guild_id]:
            self._history[guild_id][user_id] = []

        history = self._history[guild_id][user_id]

        # Simpan data minimal yang diperlukan
        entry = {
            "title": track_info.get('title', 'Unknown'),
            "url": track_info.get('webpage_url') or track_info.get('url', ''),
            "uploader": track_info.get('uploader', ''),  # Nama artis/channel
            "tags": track_info.get('tags', [])[:5],      # Max 5 tag (genre hints)
            "played_at": datetime.now().isoformat()
        }

        history.append(entry)

        # Batasi ukuran histori agar tidak membengkak
        # Hapus yang paling lama jika melebihi batas
        if len(history) > MAX_HISTORY_PER_USER:
            self._history[guild_id][user_id] = history[-MAX_HISTORY_PER_USER:]

    # ─────────────────────────────────────────────────
    # ANALYZE: Ekstrak preferensi dari histori
    # ─────────────────────────────────────────────────

    def _analyze_preferences(self, history: list) -> dict:
        """
        Analisis histori untuk menemukan pola kesukaan user.

        Return dict:
        {
          "top_artists": ["Artis1", "Artis2", ...],  ← 3 artis terbanyak
          "top_tags":    ["pop", "lofi", ...],        ← 3 tag terbanyak
          "recent_titles": ["judul1", "judul2", ...]  ← 5 judul terbaru
        }
        """
        # Counter menghitung frekuensi kemunculan tiap nilai
        artist_counter = Counter()
        tag_counter = Counter()
        recent_titles = []

        for track in history:
            # Hitung artis
            uploader = track.get('uploader', '').strip()
            if uploader:
                artist_counter[uploader] += 1

            # Hitung tag (genre hints)
            for tag in track.get('tags', []):
                if isinstance(tag, str) and len(tag) > 2:
                    tag_counter[tag.lower()] += 1

        # Ambil 5 lagu terbaru untuk konteks "mood saat ini"
        recent_titles = [t['title'] for t in history[-5:]]

        return {
            "top_artists": [a for a, _ in artist_counter.most_common(3)],
            "top_tags":    [t for t, _ in tag_counter.most_common(3)],
            "recent_titles": recent_titles
        }

    # ─────────────────────────────────────────────────
    # RECOMMEND: Generate rekomendasi
    # ─────────────────────────────────────────────────

    async def get_recommendations(
        self,
        guild_id: int,
        user_id: int,
        count: int = 5
    ) -> list[dict]:
        """
        Generate rekomendasi lagu untuk user berdasarkan histori.

        Parameter:
            count : berapa lagu yang direkomendasikan (default 5)

        Return:
            list of dict:
            [{"title": ..., "url": ..., "thumbnail": ..., "reason": ...}]

        ALUR:
        1. Cek histori → jika kosong, return lagu popular generic
        2. Analisis preferensi (artis & tag terbanyak)
        3. Buat query pencarian berdasarkan artis/tag
        4. Fetch hasil dari YouTube, return ke user
        """

        # Ambil histori user
        user_history = self._history.get(guild_id, {}).get(user_id, [])

        # Kumpulkan URL yang sudah diputar untuk filter duplikat
        played_urls = {t['url'] for t in user_history}

        # ── Kasus: histori kosong ──
        if not user_history:
            return await self._get_generic_recommendations(count)

        # ── Analisis preferensi ──
        prefs = self._analyze_preferences(user_history)
        recommendations = []

        # ── Strategi 1: Berdasarkan artis favorit ──
        for artist in prefs['top_artists'][:2]:  # Max 2 artis
            if len(recommendations) >= count:
                break

            query = f"ytsearch5:{artist} best songs"
            results = await self._search_youtube(query)

            for r in results:
                url = r.get('url') or f"https://youtube.com/watch?v={r.get('id', '')}"
                if url and url not in played_urls:
                    recommendations.append({
                        "title": r.get('title', 'Unknown'),
                        "url": url,
                        "thumbnail": r.get('thumbnail', ''),
                        "reason": f"Karena kamu sering dengar **{artist}**"
                    })
                    played_urls.add(url)  # Cegah duplikat antar rekomendasi
                    if len(recommendations) >= count:
                        break

        # ── Strategi 2: Berdasarkan genre/tag (jika masih kurang) ──
        for tag in prefs['top_tags'][:2]:
            if len(recommendations) >= count:
                break

            query = f"ytsearch5:best {tag} music"
            results = await self._search_youtube(query)

            for r in results:
                url = r.get('url') or f"https://youtube.com/watch?v={r.get('id', '')}"
                if url and url not in played_urls:
                    recommendations.append({
                        "title": r.get('title', 'Unknown'),
                        "url": url,
                        "thumbnail": r.get('thumbnail', ''),
                        "reason": f"Berdasarkan genre **{tag}** yang kamu suka"
                    })
                    played_urls.add(url)
                    if len(recommendations) >= count:
                        break

        # ── Fallback: jika masih kurang, tambahkan generic ──
        if len(recommendations) < count:
            generic = await self._get_generic_recommendations(count - len(recommendations))
            recommendations.extend(generic)

        return recommendations[:count]

    async def _search_youtube(self, query: str) -> list:
        """Helper: jalankan pencarian YouTube dengan yt-dlp."""
        try:
            with yt_dlp.YoutubeDL(YDL_SEARCH_OPTIONS) as ydl:
                results = ydl.extract_info(query, download=False)
                return results.get('entries', [])
        except Exception as e:
            print(f"❌ Recommender search error: {e}")
            return []

    async def _get_generic_recommendations(self, count: int) -> list[dict]:
        """
        Rekomendasi generic untuk user baru / histori kosong.
        Menggunakan daftar query populer yang telah dikurasi.
        """
        # Daftar query populer sebagai fallback
        POPULAR_QUERIES = [
            "trending music 2024",
            "best pop hits 2024",
            "top viral songs",
            "best indie music 2024",
            "chill lofi hip hop",
        ]

        query = f"ytsearch{count}:{random.choice(POPULAR_QUERIES)}"
        results = await self._search_youtube(query)

        return [
            {
                "title": r.get('title', 'Unknown'),
                "url": r.get('url') or f"https://youtube.com/watch?v={r.get('id', '')}",
                "thumbnail": r.get('thumbnail', ''),
                "reason": "Lagu populer saat ini"
            }
            for r in results[:count]
            if r.get('id')
        ]

    def get_history_count(self, guild_id: int, user_id: int) -> int:
        """Kembalikan jumlah lagu dalam histori user."""
        return len(self._history.get(guild_id, {}).get(user_id, []))

    def clear_history(self, guild_id: int, user_id: int):
        """Hapus histori user (untuk command /clearhistory)."""
        if guild_id in self._history and user_id in self._history[guild_id]:
            self._history[guild_id][user_id] = []