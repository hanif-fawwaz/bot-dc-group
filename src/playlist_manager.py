"""
playlist_manager.py - Sistem Simpan & Load Playlist Lokal
==========================================================

CARA KERJA:
1. Data playlist disimpan dalam file JSON per-guild
2. Setiap guild punya file: playlists/{guild_id}.json
3. Format JSON:
   {
     "nama_playlist": {
       "created_by": "username",
       "created_at": "2024-01-01T00:00:00",
       "tracks": [
         {"title": "...", "url": "..."},
         ...
       ]
     }
   }

CARA PAKAI DI main_bot.py:
    from playlist_manager import PlaylistManager
    pl = PlaylistManager()

    # Simpan lagu ke playlist
    pl.add_track(guild_id, "lofi", {"title": "...", "url": "..."}, "username")

    # Load semua lagu dari playlist ke queue
    tracks = pl.get_tracks(guild_id, "lofi")
    for t in tracks:
        await queue.put(t["url"])
"""

import json
import os
from datetime import datetime


# ────────────────────────────────────────────────────────
# FOLDER tempat semua file playlist disimpan
# Satu file JSON per guild: playlists/123456789.json
# ────────────────────────────────────────────────────────
PLAYLISTS_DIR = "playlists"


class PlaylistManager:
    """
    Manajer playlist berbasis file JSON.

    Tidak menggunakan database agar mudah di-setup
    tanpa perlu install SQLite/PostgreSQL tambahan.
    File JSON cukup untuk bot skala kecil-menengah.
    """

    def __init__(self):
        # Buat folder playlists jika belum ada
        os.makedirs(PLAYLISTS_DIR, exist_ok=True)

    # ──────────────────────────────────────────────
    # PRIVATE HELPERS: baca/tulis file JSON
    # ──────────────────────────────────────────────

    def _get_filepath(self, guild_id: int) -> str:
        """Kembalikan path file JSON untuk guild tertentu."""
        return os.path.join(PLAYLISTS_DIR, f"{guild_id}.json")

    def _load(self, guild_id: int) -> dict:
        """
        Muat data playlist dari file JSON.
        Return dict kosong {} jika file belum ada.
        """
        path = self._get_filepath(guild_id)
        if not os.path.exists(path):
            return {}
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            # File korup → kembalikan kosong, jangan crash
            return {}

    def _save(self, guild_id: int, data: dict):
        """
        Simpan data playlist ke file JSON.
        indent=2 agar file mudah dibaca manusia jika perlu debug.
        """
        path = self._get_filepath(guild_id)
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    # ──────────────────────────────────────────────
    # PUBLIC API: operasi playlist
    # ──────────────────────────────────────────────

    def create_playlist(self, guild_id: int, name: str, username: str) -> bool:
        """
        Buat playlist baru.

        Return:
            True  → berhasil dibuat
            False → playlist dengan nama itu sudah ada
        """
        data = self._load(guild_id)
        name_lower = name.lower()

        if name_lower in data:
            return False  # Sudah ada

        # Struktur awal playlist baru
        data[name_lower] = {
            "created_by": username,
            "created_at": datetime.now().isoformat(),
            "tracks": []
        }
        self._save(guild_id, data)
        return True

    def delete_playlist(self, guild_id: int, name: str) -> bool:
        """
        Hapus playlist.

        Return:
            True  → berhasil dihapus
            False → playlist tidak ditemukan
        """
        data = self._load(guild_id)
        name_lower = name.lower()

        if name_lower not in data:
            return False

        del data[name_lower]
        self._save(guild_id, data)
        return True

    def add_track(self, guild_id: int, playlist_name: str,
                  track_info: dict, username: str) -> str:
        """
        Tambah satu lagu ke playlist.

        Parameter:
            track_info : dict dengan key 'title' dan 'url'
                         (bisa langsung dari info yt-dlp)

        Return:
            'ok'          → berhasil
            'not_found'   → playlist tidak ada
            'duplicate'   → lagu sudah ada di playlist
        """
        data = self._load(guild_id)
        name_lower = playlist_name.lower()

        if name_lower not in data:
            return 'not_found'

        # Cek duplikat berdasarkan URL
        existing_urls = {t['url'] for t in data[name_lower]['tracks']}
        track_url = track_info.get('webpage_url') or track_info.get('url', '')

        if track_url in existing_urls:
            return 'duplicate'

        # Simpan hanya data yang diperlukan (hemat storage)
        data[name_lower]['tracks'].append({
            "title": track_info.get('title', 'Unknown'),
            "url": track_url,
            "duration": track_info.get('duration', 0),
            "added_by": username,
            "added_at": datetime.now().isoformat()
        })

        self._save(guild_id, data)
        return 'ok'

    def remove_track(self, guild_id: int, playlist_name: str, index: int) -> bool:
        """
        Hapus lagu dari playlist berdasarkan posisi (1-based index).

        Return:
            True  → berhasil
            False → playlist/index tidak valid
        """
        data = self._load(guild_id)
        name_lower = playlist_name.lower()

        if name_lower not in data:
            return False

        tracks = data[name_lower]['tracks']
        if index < 1 or index > len(tracks):
            return False

        removed = tracks.pop(index - 1)  # pop() hapus & kembalikan item
        self._save(guild_id, data)
        print(f"🗑️ Removed '{removed['title']}' from playlist '{name_lower}'")
        return True

    def get_tracks(self, guild_id: int, playlist_name: str) -> list | None:
        """
        Ambil semua lagu dari playlist.

        Return:
            list of dict  → jika ditemukan
            None          → jika playlist tidak ada
        """
        data = self._load(guild_id)
        name_lower = playlist_name.lower()

        if name_lower not in data:
            return None

        return data[name_lower]['tracks']

    def list_playlists(self, guild_id: int) -> list[dict]:
        """
        Daftar semua playlist di guild beserta info ringkas.

        Return:
            list of dict: [{"name": ..., "track_count": ..., "created_by": ...}]
        """
        data = self._load(guild_id)
        result = []

        for name, info in data.items():
            result.append({
                "name": name,
                "track_count": len(info.get('tracks', [])),
                "created_by": info.get('created_by', 'Unknown'),
                "created_at": info.get('created_at', '')
            })

        return result

    def playlist_exists(self, guild_id: int, name: str) -> bool:
        """Cek apakah playlist dengan nama tersebut ada."""
        data = self._load(guild_id)
        return name.lower() in data

    def get_info(self, guild_id: int, name: str) -> dict | None:
        """
        Ambil informasi lengkap playlist (tanpa track list).
        Berguna untuk menampilkan metadata saat preview.
        """
        data = self._load(guild_id)
        name_lower = name.lower()

        if name_lower not in data:
            return None

        info = dict(data[name_lower])
        del info['tracks']  # Jangan include track list agar ringan
        info['name'] = name_lower
        info['track_count'] = len(data[name_lower]['tracks'])
        return info