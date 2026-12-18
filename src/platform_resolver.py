"""
platform_resolver.py
Deteksi otomatis platform dari URL dan resolve ke audio stream.
Support: YouTube, Spotify, SoundCloud, Apple Music, file lokal/internal
"""

import re
import os
import yt_dlp

# ─────────────────────────────────────────────
# KONSTANTA PATTERN URL
# ─────────────────────────────────────────────

PATTERNS = {
    "youtube":      re.compile(r"(youtube\.com|youtu\.be)"),
    "spotify_track":re.compile(r"open\.spotify\.com/track/"),
    "spotify_pl":   re.compile(r"open\.spotify\.com/playlist/"),
    "spotify_album":re.compile(r"open\.spotify\.com/album/"),
    "soundcloud":   re.compile(r"soundcloud\.com/"),
    "apple_music":  re.compile(r"music\.apple\.com/"),
    "local_file":   re.compile(r"^(file://|/|[A-Za-z]:\\|\\\\)"),
    "discord_attach": re.compile(r"cdn\.discordapp\.com|media\.discordapp\.net"),
}

# Format audio yang didukung untuk file lokal
SUPPORTED_AUDIO_EXTS = {".mp3", ".wav", ".flac", ".ogg", ".m4a", ".aac", ".opus", ".wma"}

# ─────────────────────────────────────────────
# DETEKSI PLATFORM
# ─────────────────────────────────────────────

def detect_platform(query: str) -> str:
    """
    Deteksi platform dari query/URL.
    Return: 'youtube' | 'spotify_track' | 'spotify_pl' | 'spotify_album' |
            'soundcloud' | 'apple_music' | 'local_file' | 'discord_attach' | 'search'
    """
    q = query.strip()

    for platform, pattern in PATTERNS.items():
        if pattern.search(q):
            return platform

    # Kalau bukan URL sama sekali → keyword search
    return "search"


def is_local_file(path: str) -> bool:
    """Cek apakah path adalah file audio lokal yang valid"""
    if path.startswith("file://"):
        path = path[7:]
    _, ext = os.path.splitext(path.lower())
    return ext in SUPPORTED_AUDIO_EXTS and os.path.isfile(path)


# ─────────────────────────────────────────────
# YT-DLP OPTIONS PER PLATFORM
# ─────────────────────────────────────────────

def get_ydl_options(platform: str) -> dict:
    """Return yt-dlp options yang optimal untuk tiap platform"""
    base = {
        'format': 'bestaudio[ext=m4a]/bestaudio/best',
        'quiet': True,
        'no_warnings': True,
        'extract_flat': False,
        'noplaylist': True,
        'force_ipv4': True,
    }

    if platform == "soundcloud":
        base['format'] = 'bestaudio/best'

    elif platform in ("apple_music",):
        # Apple Music butuh cookies/auth biasanya, fallback ke search YouTube
        base['default_search'] = 'ytsearch'

    elif platform == "search":
        base['default_search'] = 'ytsearch'

    return base


# ─────────────────────────────────────────────
# RESOLVE APPLE MUSIC → YouTube SEARCH QUERY
# ─────────────────────────────────────────────

def resolve_apple_music(url: str) -> str | None:
    """
    Apple Music tidak bisa di-stream langsung.
    Ambil metadata (title + artist) dari URL, lalu return search query untuk YouTube.
    """
    try:
        # Coba ambil info via yt-dlp (kadang berhasil kalau ada embed)
        ydl_opts = {
            'quiet': True,
            'no_warnings': True,
            'simulate': True,
        }
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            if info:
                title = info.get('title', '')
                artist = info.get('artist') or info.get('uploader', '')
                if title:
                    return f"{artist} {title}".strip()
    except Exception:
        pass

    # Fallback: parse judul dari URL path
    # Format: music.apple.com/us/album/song-name/...
    match = re.search(r'/album/([^/]+)', url)
    if match:
        title = match.group(1).replace('-', ' ')
        return title

    return None


# ─────────────────────────────────────────────
# RESOLVE INFO DARI URL / QUERY
# ─────────────────────────────────────────────

def resolve_info(query: str, platform: str = None) -> dict | None:
    """
    Resolve query/URL menjadi dict info audio.
    Return dict dengan key: title, url, webpage_url, duration, thumbnail, platform
    Return None kalau gagal.
    """
    if platform is None:
        platform = detect_platform(query)

    # ── Local / Discord attachment ──
    if platform in ("local_file", "discord_attach"):
        return {
            "title": os.path.basename(query.split("?")[0]),
            "url": query,
            "webpage_url": query,
            "duration": 0,
            "thumbnail": None,
            "platform": platform,
            "is_local": True,
        }

    # ── Apple Music → fallback ke YouTube search ──
    if platform == "apple_music":
        search_query = resolve_apple_music(query)
        if not search_query:
            return None
        platform = "search"
        query = search_query

    # ── yt-dlp untuk semua platform lainnya ──
    ydl_opts = get_ydl_options(platform)

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(query, download=False)
            if not info:
                return None
            if 'entries' in info:
                info = info['entries'][0]

        return {
            "title":       info.get("title", "Unknown"),
            "url":         info.get("url") or info.get("webpage_url"),
            "webpage_url": info.get("webpage_url", query),
            "duration":    info.get("duration", 0),
            "thumbnail":   info.get("thumbnail"),
            "platform":    platform,
            "is_local":    False,
            "_raw":        info,  # simpan raw untuk keperluan lain
        }

    except Exception as e:
        print(f"[platform_resolver] Error resolving '{query}': {e}")
        return None


# ─────────────────────────────────────────────
# RESOLVE PLAYLIST / ALBUM
# ─────────────────────────────────────────────

def resolve_playlist(url: str, platform: str = None, max_tracks: int = 50) -> list[str]:
    """
    Resolve playlist/album URL → list of query strings.
    Return list of webpage_url atau search queries.
    """
    if platform is None:
        platform = detect_platform(url)

    ydl_opts = get_ydl_options(platform)
    ydl_opts['extract_flat'] = 'in_playlist'
    ydl_opts['noplaylist'] = False

    queries = []
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            if not info:
                return []

            entries = info.get('entries', [])
            for entry in entries[:max_tracks]:
                q = entry.get('url') or entry.get('webpage_url')
                if q:
                    queries.append(q)

    except Exception as e:
        print(f"[platform_resolver] Error resolving playlist '{url}': {e}")

    return queries


# ─────────────────────────────────────────────
# HELPER: EMOJI PLATFORM
# ─────────────────────────────────────────────

PLATFORM_EMOJI = {
    "youtube":        "▶️",
    "spotify_track":  "🟢",
    "spotify_pl":     "🟢",
    "spotify_album":  "🟢",
    "soundcloud":     "🟠",
    "apple_music":    "🍎",
    "local_file":     "📁",
    "discord_attach": "📎",
    "search":         "🔍",
}

PLATFORM_NAME = {
    "youtube":        "YouTube",
    "spotify_track":  "Spotify",
    "spotify_pl":     "Spotify Playlist",
    "spotify_album":  "Spotify Album",
    "soundcloud":     "SoundCloud",
    "apple_music":    "Apple Music",
    "local_file":     "Local File",
    "discord_attach": "Discord Upload",
    "search":         "Search",
}

def platform_label(platform: str) -> str:
    emoji = PLATFORM_EMOJI.get(platform, "🎵")
    name  = PLATFORM_NAME.get(platform, platform.title())
    return f"{emoji} {name}"