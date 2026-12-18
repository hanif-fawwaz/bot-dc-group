"""
main_bot.py
============
Bot musik Discord lengkap — gabungan semua fitur:

✅ Multi-platform      : YouTube, Spotify, SoundCloud, Apple Music, keyword search
✅ File Upload         : Putar file audio yang di-upload ke Discord
✅ Local File          : Putar file dari storage lokal via /playfile
✅ Loop Modes          : off | song | queue
✅ Player UI           : Tombol interaktif (PlayerUI)
✅ Autoplay System     : Lanjut otomatis saat queue habis
✅ Playlist Manager    : Simpan, load, kelola playlist
✅ Music Recommender   : Rekomendasi berdasarkan histori dengar
✅ Volume Control      : Set volume 1–100
✅ Now Playing Bar     : Progress bar dengan timestamp
✅ Debug Command       : Info lengkap status bot

Commands:
  /play, /playfile, /skip, /pause, /resume, /stop
  /queue, /nowplaying, /loop, /volume, /join, /leave
  /remove, /autoplay, /playlist, /recommend, /clearhistory, /debug
"""

import discord
from discord.ext import commands
import yt_dlp
import asyncio
import time
import os

# ─────────────────────────────────────────────
# Import modul eksternal
# ─────────────────────────────────────────────
from src.autoplay import AutoplayManager
from src.playlist_manager import PlaylistManager
from src.recommender import MusicRecommender
from src.spotify_bot import get_track_query, get_playlist_queries
from src.ui_bot import PlayerUI
from src.platform_resolver import (
    detect_platform, resolve_info, resolve_playlist,
    platform_label, SUPPORTED_AUDIO_EXTS
)

# ─────────────────────────────────────────────
# BOT SETUP
# ─────────────────────────────────────────────

intents = discord.Intents.default()
intents.message_content = True
intents.voice_states = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)

FFMPEG_PATH = r"C:\ffmpeg\bin\ffmpeg.exe"

if os.path.exists(FFMPEG_PATH):
    print(f"✅ FFmpeg found at: {FFMPEG_PATH}")
else:
    print(f"❌ FFmpeg not found at: {FFMPEG_PATH}")
    FFMPEG_PATH = None

FFMPEG_OPTIONS = {
    'before_options':
        '-reconnect 1 '
        '-reconnect_streamed 1 '
        '-reconnect_delay_max 10 '
        '-reconnect_on_network_error 1 '
        '-reconnect_on_http_error 4xx,5xx '
        '-loglevel panic',
    'options': '-vn -bufsize 512k'
}

# ─────────────────────────────────────────────
# STATE MANAGEMENT
# ─────────────────────────────────────────────

guild_data  = {}
loop_modes  = {}

# Manager objects — satu instance, menyimpan data per guild_id
autoplay_manager = AutoplayManager()
playlist_manager = PlaylistManager()
recommender      = MusicRecommender()

# Siapa yang terakhir request lagu per guild (untuk histori recommender)
last_requester: dict[int, int] = {}  # { guild_id: user_id }


def get_loop_mode(guild_id):
    return loop_modes.get(guild_id, "off")

def set_loop_mode(guild_id, mode):
    loop_modes[guild_id] = mode

def get_guild_data(guild_id):
    if guild_id not in guild_data:
        guild_data[guild_id] = {
            "queue":       asyncio.Queue(),
            "now_playing": None,
            "start_time":  None,
            "duration":    None,
        }
    return guild_data[guild_id]

# ─────────────────────────────────────────────
# FFMPEG SOURCE FACTORY
# ─────────────────────────────────────────────

def make_audio_source(info: dict) -> discord.AudioSource:
    """
    Buat FFmpegPCMAudio dari info dict.
    Bedakan file lokal/Discord attachment (tanpa reconnect) vs stream URL.
    """
    url      = info["url"]
    is_local = info.get("is_local", False)

    if is_local:
        opts = {'options': '-vn'}
        return discord.FFmpegPCMAudio(url, executable=FFMPEG_PATH, **opts)
    else:
        return discord.FFmpegPCMAudio(url, executable=FFMPEG_PATH, **FFMPEG_OPTIONS)

# ─────────────────────────────────────────────
# PLAY NEXT
# ─────────────────────────────────────────────

async def play_next(guild, voice_client, channel):
    """
    Memutar lagu berikutnya dari queue.

    Urutan prioritas:
    1. Loop song  → ulangi lagu yang sama
    2. Queue      → ambil lagu berikutnya
    3. Loop queue → re-enqueue lagu yang baru selesai
    4. Autoplay   → cari lagu terkait otomatis
    5. Selesai    → kirim pesan queue habis
    """
    data = get_guild_data(guild.id)
    mode = get_loop_mode(guild.id)

    if not voice_client or not voice_client.is_connected():
        return

    # ── Tentukan query berikutnya ──
    if mode == "song" and data["now_playing"]:
        query = data["now_playing"]["webpage_url"]
    else:
        if data["queue"].empty():
            if mode == "queue" and data["now_playing"]:
                await data["queue"].put(data["now_playing"]["webpage_url"])

            elif autoplay_manager.is_enabled(guild.id) and data["now_playing"]:
                # Autoplay: cari lagu terkait
                last_url = data["now_playing"].get("webpage_url", "")
                if last_url:
                    print(f"🎵 Autoplay aktif di guild {guild.id}, mencari lagu terkait...")
                    next_url = await autoplay_manager.get_related(guild.id, last_url)
                    if next_url:
                        await data["queue"].put(next_url)
                    else:
                        data["now_playing"] = None
                        return await channel.send("✅ Queue habis! (Autoplay tidak menemukan lagu terkait)")
                else:
                    data["now_playing"] = None
                    return await channel.send("✅ Queue habis!")
            else:
                data["now_playing"] = None
                return await channel.send("✅ Queue habis!")

        query = await data["queue"].get()

        if mode == "queue":
            await data["queue"].put(query)

    # ── Resolve info audio ──
    try:
        platform = detect_platform(query)
        info     = resolve_info(query, platform)

        if not info:
            await channel.send(f"❌ Tidak bisa memutar: `{query}`")
            return bot.loop.create_task(play_next(guild, voice_client, channel))

        data["now_playing"] = info
        data["start_time"]  = time.time()
        data["duration"]    = info.get("duration", 0)

        # Catat ke histori recommender
        requester_id = last_requester.get(guild.id)
        if requester_id:
            recommender.record_play(guild.id, requester_id, info)

        source = make_audio_source(info)

        def after_playing(error):
            if error:
                print(f"[Player Error] {error}")
            bot.loop.create_task(play_next(guild, voice_client, channel))

        voice_client.play(source, after=after_playing)

        label          = platform_label(platform)
        autoplay_badge = " 🔄 *[Autoplay]*" if autoplay_manager.is_enabled(guild.id) else ""
        view           = PlayerUI(guild, get_loop_mode, set_loop_mode)

        await channel.send(
            f"🎵 **Now Playing:** {info['title']}{autoplay_badge}\n"
            f"Platform: {label}",
            view=view
        )

    except Exception as e:
        print(f"[play_next] Error: {e}")
        await channel.send(f"❌ Error memutar: {e}")
        bot.loop.create_task(play_next(guild, voice_client, channel))

# ─────────────────────────────────────────────
# EVENTS
# ─────────────────────────────────────────────

@bot.event
async def on_ready():
    try:
        synced = await bot.tree.sync()
        print(f"✅ Bot online: {bot.user}")
        print(f"✅ Synced {len(synced)} slash commands")
    except Exception as e:
        print(f"❌ Error syncing: {e}")

@bot.event
async def on_voice_state_update(member, before, after):
    if member.id == bot.user.id:
        return
    vc = member.guild.voice_client
    if vc and len(vc.channel.members) == 1:
        autoplay_manager.disable(member.guild.id)
        await vc.disconnect()

# ─────────────────────────────────────────────
# MESSAGE EVENT — handle file upload dari user
# ─────────────────────────────────────────────

@bot.event
async def on_message(message):
    """
    Handle upload file audio langsung ke Discord.
    User cukup upload file .mp3/.flac/dll ke channel
    dan bot akan otomatis memutarnya.
    """
    await bot.process_commands(message)

    if message.author.bot:
        return
    if not message.attachments:
        return

    audio_attachments = [
        a for a in message.attachments
        if any(a.filename.lower().endswith(ext) for ext in SUPPORTED_AUDIO_EXTS)
    ]

    if not audio_attachments:
        return

    if not message.author.voice:
        return await message.channel.send("❌ Join voice channel dulu untuk memutar file!")

    guild = message.guild
    vc    = guild.voice_client

    if not vc or not vc.is_connected():
        try:
            vc = await message.author.voice.channel.connect()
            await asyncio.sleep(0.5)
        except Exception as e:
            return await message.channel.send(f"❌ Gagal join channel: {e}")

    data  = get_guild_data(guild.id)
    added = []

    for attachment in audio_attachments:
        await data["queue"].put(attachment.url)
        added.append(attachment.filename)

    names = ", ".join(f"**{n}**" for n in added)
    await message.channel.send(f"📎 Ditambahkan ke queue: {names}")

    if not vc.is_playing() and vc.is_connected():
        await play_next(guild, vc, message.channel)

# ─────────────────────────────────────────────
# COMMAND: PLAY
# ─────────────────────────────────────────────

@bot.tree.command(name="play", description="Play musik dari YouTube, Spotify, SoundCloud, Apple Music, atau keyword search")
async def play(interaction: discord.Interaction, query: str):
    await interaction.response.defer()
    guild = interaction.guild

    if not interaction.user.voice:
        return await interaction.followup.send("❌ Kamu harus join voice channel dulu!")

    # Catat requester untuk histori recommender
    last_requester[guild.id] = interaction.user.id

    vc = guild.voice_client
    if not vc or not vc.is_connected():
        try:
            if vc:
                await vc.disconnect()
            vc = await interaction.user.voice.channel.connect()
            await asyncio.sleep(1)
        except Exception as e:
            return await interaction.followup.send(f"❌ Error join channel: {e}")

    data     = get_guild_data(guild.id)
    platform = detect_platform(query)

    # ── Spotify Track ──
    if platform == "spotify_track":
        search_query = get_track_query(query)
        if not search_query:
            return await interaction.followup.send("❌ Gagal ambil info dari Spotify")
        query    = search_query
        platform = "search"

    # ── Spotify Playlist / Album ──
    elif platform in ("spotify_pl", "spotify_album"):
        tracks = get_playlist_queries(query)
        if not tracks:
            return await interaction.followup.send("❌ Gagal ambil playlist dari Spotify")
        for q in tracks:
            await data["queue"].put(q)
        await interaction.followup.send(
            f"🟢 **Spotify** — Ditambahkan **{len(tracks)} lagu** ke queue"
        )
        if not vc.is_playing():
            await play_next(guild, vc, interaction.channel)
        return

    # ── SoundCloud Playlist ──
    elif platform == "soundcloud" and "/sets/" in query:
        tracks = resolve_playlist(query, platform)
        if not tracks:
            return await interaction.followup.send("❌ Gagal ambil playlist SoundCloud")
        for q in tracks:
            await data["queue"].put(q)
        await interaction.followup.send(
            f"🟠 **SoundCloud** — Ditambahkan **{len(tracks)} lagu** ke queue"
        )
        if not vc.is_playing():
            await play_next(guild, vc, interaction.channel)
        return

    # ── YouTube Playlist ──
    elif platform == "youtube" and ("list=" in query or "/playlist" in query):
        tracks = resolve_playlist(query, platform)
        if not tracks:
            return await interaction.followup.send("❌ Gagal ambil playlist YouTube")
        for q in tracks:
            await data["queue"].put(q)
        await interaction.followup.send(
            f"▶️ **YouTube** — Ditambahkan **{len(tracks)} lagu** ke queue"
        )
        if not vc.is_playing():
            await play_next(guild, vc, interaction.channel)
        return

    # ── Single track / keyword search ──
    await data["queue"].put(query)
    label = platform_label(platform)
    await interaction.followup.send(f"➕ Ditambahkan ke queue [{label}]: **{query}**")

    if not vc.is_playing():
        await play_next(guild, vc, interaction.channel)

# ─────────────────────────────────────────────
# COMMAND: PLAYFILE — Putar file lokal
# ─────────────────────────────────────────────

@bot.tree.command(name="playfile", description="Putar file audio lokal dari path (storage internal/lokal)")
async def playfile(interaction: discord.Interaction, path: str):
    await interaction.response.defer()

    if not interaction.user.voice:
        return await interaction.followup.send("❌ Join voice channel dulu!")

    if path.startswith("file://"):
        path = path[7:]

    _, ext = os.path.splitext(path.lower())
    if ext not in SUPPORTED_AUDIO_EXTS:
        exts = ", ".join(SUPPORTED_AUDIO_EXTS)
        return await interaction.followup.send(
            f"❌ Format tidak didukung. Format yang bisa diputar:\n`{exts}`"
        )

    if not os.path.isfile(path):
        return await interaction.followup.send(f"❌ File tidak ditemukan:\n`{path}`")

    guild = interaction.guild
    vc    = guild.voice_client
    if not vc or not vc.is_connected():
        try:
            vc = await interaction.user.voice.channel.connect()
            await asyncio.sleep(0.5)
        except Exception as e:
            return await interaction.followup.send(f"❌ Error join: {e}")

    data = get_guild_data(guild.id)
    await data["queue"].put(path)
    await interaction.followup.send(f"📁 Ditambahkan ke queue: **{os.path.basename(path)}**")

    if not vc.is_playing():
        await play_next(guild, vc, interaction.channel)

# ─────────────────────────────────────────────
# COMMAND: SKIP / PAUSE / RESUME / STOP
# ─────────────────────────────────────────────

@bot.tree.command(name="skip", description="Skip lagu saat ini")
async def skip(interaction: discord.Interaction):
    vc = interaction.guild.voice_client
    if not vc:
        return await interaction.response.send_message("❌ Bot tidak di voice channel")
    if vc.is_playing():
        vc.stop()
        await interaction.response.send_message("⏭️ Skipped!")
    else:
        await interaction.response.send_message("❌ Tidak ada lagu yang diputar")

@bot.tree.command(name="pause", description="Pause lagu")
async def pause(interaction: discord.Interaction):
    vc = interaction.guild.voice_client
    if vc and vc.is_playing():
        vc.pause()
        await interaction.response.send_message("⏸️ Paused")
    else:
        await interaction.response.send_message("❌ Tidak ada lagu yang diputar")

@bot.tree.command(name="resume", description="Resume lagu")
async def resume(interaction: discord.Interaction):
    vc = interaction.guild.voice_client
    if vc and vc.is_paused():
        vc.resume()
        await interaction.response.send_message("▶️ Resumed")
    else:
        await interaction.response.send_message("❌ Tidak ada lagu yang di-pause")

@bot.tree.command(name="stop", description="Stop musik dan clear queue")
async def stop(interaction: discord.Interaction):
    vc = interaction.guild.voice_client
    if not vc:
        return await interaction.response.send_message("❌ Bot tidak di voice channel")

    data = get_guild_data(interaction.guild.id)
    while not data["queue"].empty():
        await data["queue"].get()
    data["now_playing"] = None

    # Nonaktifkan autoplay saat stop
    autoplay_manager.disable(interaction.guild.id)

    if vc.is_playing():
        vc.stop()
    await vc.disconnect()
    await interaction.response.send_message("⏹️ Stopped dan disconnected")

# ─────────────────────────────────────────────
# COMMAND: QUEUE
# ─────────────────────────────────────────────

@bot.tree.command(name="queue", description="Tampilkan queue saat ini")
async def show_queue(interaction: discord.Interaction):
    data = get_guild_data(interaction.guild.id)

    if data["queue"].empty():
        return await interaction.response.send_message("📜 Queue kosong")

    items = list(data["queue"]._queue)
    lines = []
    for i, q in enumerate(items[:10], 1):
        plat    = detect_platform(q)
        label   = platform_label(plat)
        display = os.path.basename(q) if plat == "local_file" else q
        display = display[:60] + "…" if len(display) > 60 else display
        lines.append(f"`{i}.` {label} {display}")

    total = len(items)
    text  = "\n".join(lines)
    if total > 10:
        text += f"\n\n… dan {total - 10} lagu lainnya"

    await interaction.response.send_message(f"📜 **Queue ({total} lagu):**\n{text}")

# ─────────────────────────────────────────────
# COMMAND: NOW PLAYING
# ─────────────────────────────────────────────

@bot.tree.command(name="nowplaying", description="Lagu yang sedang diputar")
async def nowplaying(interaction: discord.Interaction):
    data = get_guild_data(interaction.guild.id)

    if not data["now_playing"]:
        return await interaction.response.send_message("❌ Tidak ada lagu yang diputar")

    info     = data["now_playing"]
    elapsed  = int(time.time() - (data["start_time"] or time.time()))
    duration = data["duration"] or 0

    bar_len = 20
    filled  = min(int(bar_len * elapsed / duration), bar_len) if duration > 0 else 0
    bar     = "█" * filled + "─" * (bar_len - filled)

    def fmt(s): return f"{int(s)//60}:{int(s)%60:02d}"
    dur_str      = fmt(duration) if duration else "Live"
    plat_str     = platform_label(info.get("platform", "search"))
    autoplay_str = "\n🔄 *Autoplay aktif*" if autoplay_manager.is_enabled(interaction.guild.id) else ""

    await interaction.response.send_message(
        f"🎵 **Now Playing:**\n"
        f"**{info['title']}**\n"
        f"Platform: {plat_str}\n"
        f"`{bar}` {fmt(elapsed)} / {dur_str}"
        f"{autoplay_str}"
    )

# ─────────────────────────────────────────────
# COMMAND: JOIN / LEAVE
# ─────────────────────────────────────────────

@bot.tree.command(name="join", description="Join voice channel")
async def join(interaction: discord.Interaction):
    if not interaction.user.voice:
        return await interaction.response.send_message("❌ Kamu belum di voice channel!")
    vc = interaction.guild.voice_client
    if vc:
        await vc.move_to(interaction.user.voice.channel)
        await interaction.response.send_message(f"✅ Pindah ke **{interaction.user.voice.channel.name}**")
    else:
        try:
            await interaction.user.voice.channel.connect()
            await interaction.response.send_message(f"✅ Joined **{interaction.user.voice.channel.name}**")
        except Exception as e:
            await interaction.response.send_message(f"❌ Error: {e}")

@bot.tree.command(name="leave", description="Leave voice channel")
async def leave(interaction: discord.Interaction):
    vc = interaction.guild.voice_client
    if vc:
        autoplay_manager.disable(interaction.guild.id)
        await vc.disconnect()
        await interaction.response.send_message("👋 Left voice channel")
    else:
        await interaction.response.send_message("❌ Bot tidak di voice channel")

# ─────────────────────────────────────────────
# COMMAND: REMOVE / VOLUME / LOOP
# ─────────────────────────────────────────────

@bot.tree.command(name="remove", description="Hapus lagu dari queue berdasarkan nomor urut")
async def remove(interaction: discord.Interaction, index: int):
    data = get_guild_data(interaction.guild.id)
    q    = list(data["queue"]._queue)
    if index < 1 or index > len(q):
        return await interaction.response.send_message("❌ Index tidak valid")
    removed          = q.pop(index - 1)
    data["queue"]    = asyncio.Queue()
    for item in q:
        await data["queue"].put(item)
    await interaction.response.send_message(f"🗑️ Dihapus: **{os.path.basename(removed)}**")

@bot.tree.command(name="volume", description="Set volume (1–100)")
async def volume(interaction: discord.Interaction, level: int):
    vc = interaction.guild.voice_client
    if not vc or not vc.source:
        return await interaction.response.send_message("❌ Tidak ada lagu")
    level        = max(1, min(100, level))
    vc.source.volume = level / 100
    await interaction.response.send_message(f"🔊 Volume: {level}%")

@bot.tree.command(name="loop", description="Set loop mode: off | song | queue")
async def loop(interaction: discord.Interaction, mode: str):
    mode = mode.lower()
    if mode not in ["off", "song", "queue"]:
        return await interaction.response.send_message("❌ Pilih: off | song | queue")
    set_loop_mode(interaction.guild.id, mode)
    await interaction.response.send_message(f"🔁 Loop: **{mode.upper()}**")

# ─────────────────────────────────────────────
# COMMAND: AUTOPLAY
# ─────────────────────────────────────────────

@bot.tree.command(name="autoplay", description="Toggle autoplay on/off — otomatis putar lagu terkait saat queue habis")
async def autoplay_cmd(interaction: discord.Interaction):
    new_status = autoplay_manager.toggle(interaction.guild.id)
    emoji  = "✅" if new_status else "❌"
    status = "ON" if new_status else "OFF"
    desc   = (
        "🎵 Bot akan otomatis memutar lagu terkait saat queue habis."
        if new_status else
        "🛑 Autoplay dinonaktifkan."
    )
    await interaction.response.send_message(f"{emoji} Autoplay: **{status}**\n{desc}")

# ─────────────────────────────────────────────
# COMMAND: PLAYLIST
# ─────────────────────────────────────────────

@bot.tree.command(name="playlist", description="Kelola playlist tersimpan: create | delete | add | remove | load | list | show")
async def playlist_cmd(
    interaction: discord.Interaction,
    action: str,
    name: str  = "",
    index: int = 0
):
    """
    Actions:
    • create <name>         → Buat playlist baru
    • delete <name>         → Hapus playlist
    • add    <name>         → Tambah lagu yang sedang diputar
    • remove <name> <index> → Hapus lagu dari playlist
    • load   <name>         → Muat playlist ke queue
    • list                  → Tampilkan semua playlist
    • show   <name>         → Tampilkan isi playlist
    """
    await interaction.response.defer()
    guild_id = interaction.guild.id
    username = str(interaction.user)
    action   = action.lower()

    if action == "create":
        if not name:
            return await interaction.followup.send("❌ Masukkan nama playlist!")
        success = playlist_manager.create_playlist(guild_id, name, username)
        msg = f"✅ Playlist **{name}** berhasil dibuat!" if success else f"❌ Playlist **{name}** sudah ada!"
        await interaction.followup.send(msg)

    elif action == "delete":
        if not name:
            return await interaction.followup.send("❌ Masukkan nama playlist!")
        success = playlist_manager.delete_playlist(guild_id, name)
        msg = f"🗑️ Playlist **{name}** dihapus!" if success else f"❌ Playlist **{name}** tidak ditemukan!"
        await interaction.followup.send(msg)

    elif action == "add":
        if not name:
            return await interaction.followup.send("❌ Masukkan nama playlist!")
        data        = get_guild_data(guild_id)
        now_playing = data.get("now_playing")
        if not now_playing:
            return await interaction.followup.send("❌ Tidak ada lagu yang sedang diputar!")
        if not playlist_manager.playlist_exists(guild_id, name):
            playlist_manager.create_playlist(guild_id, name, username)
        result = playlist_manager.add_track(guild_id, name, now_playing, username)
        if result == "ok":
            await interaction.followup.send(f"✅ **{now_playing['title']}** ditambahkan ke playlist **{name}**!")
        elif result == "duplicate":
            await interaction.followup.send(f"⚠️ Lagu ini sudah ada di playlist **{name}**!")
        else:
            await interaction.followup.send("❌ Error menambah lagu!")

    elif action == "remove":
        if not name or index < 1:
            return await interaction.followup.send("❌ Contoh: `/playlist remove lofi-vibes 3`")
        success = playlist_manager.remove_track(guild_id, name, index)
        msg = f"🗑️ Lagu #{index} dihapus dari **{name}**!" if success else "❌ Index tidak valid atau playlist tidak ditemukan!"
        await interaction.followup.send(msg)

    elif action == "load":
        if not name:
            return await interaction.followup.send("❌ Masukkan nama playlist!")
        tracks = playlist_manager.get_tracks(guild_id, name)
        if tracks is None:
            return await interaction.followup.send(f"❌ Playlist **{name}** tidak ditemukan!")
        if not tracks:
            return await interaction.followup.send(f"⚠️ Playlist **{name}** kosong!")
        data = get_guild_data(guild_id)
        for track in tracks:
            await data["queue"].put(track["url"])
        await interaction.followup.send(f"📂 Memuat playlist **{name}**: **{len(tracks)} lagu** ke queue!")
        vc = interaction.guild.voice_client
        if vc and vc.is_connected() and not vc.is_playing():
            await play_next(interaction.guild, vc, interaction.channel)

    elif action == "list":
        playlists = playlist_manager.list_playlists(guild_id)
        if not playlists:
            return await interaction.followup.send("📋 Belum ada playlist tersimpan!")
        lines = [f"• **{pl['name']}** — {pl['track_count']} lagu (by {pl['created_by']})" for pl in playlists]
        await interaction.followup.send(f"📋 **Daftar Playlist:**\n" + "\n".join(lines))

    elif action == "show":
        if not name:
            return await interaction.followup.send("❌ Masukkan nama playlist!")
        tracks = playlist_manager.get_tracks(guild_id, name)
        if tracks is None:
            return await interaction.followup.send(f"❌ Playlist **{name}** tidak ditemukan!")
        if not tracks:
            return await interaction.followup.send(f"⚠️ Playlist **{name}** kosong!")
        lines = [f"{i+1}. {t['title']}" for i, t in enumerate(tracks[:15])]
        text  = "\n".join(lines)
        if len(tracks) > 15:
            text += f"\n\n... dan {len(tracks) - 15} lagu lainnya"
        await interaction.followup.send(f"📋 **Playlist '{name}'** ({len(tracks)} lagu):\n{text}")

    else:
        await interaction.followup.send(
            "❌ Action tidak valid!\n"
            "Pilihan: `create` | `delete` | `add` | `remove` | `load` | `list` | `show`"
        )

# ─────────────────────────────────────────────
# COMMAND: RECOMMEND
# ─────────────────────────────────────────────

@bot.tree.command(name="recommend", description="Rekomendasi musik berdasarkan histori dengarmu")
async def recommend_cmd(interaction: discord.Interaction, count: int = 5):
    await interaction.response.defer()

    count         = max(1, min(count, 10))
    history_count = recommender.get_history_count(interaction.guild.id, interaction.user.id)

    note = (
        "*(Belum ada histori, menampilkan lagu populer)*\n\n"
        if history_count == 0 else
        f"*(Berdasarkan {history_count} lagu yang pernah kamu putar)*\n\n"
    )

    await interaction.followup.send(
        f"🔍 Mencari rekomendasi untuk **{interaction.user.display_name}**...\n{note}"
    )

    suggestions = await recommender.get_recommendations(
        interaction.guild.id, interaction.user.id, count
    )

    if not suggestions:
        return await interaction.channel.send("❌ Tidak bisa menemukan rekomendasi saat ini.")

    lines = [
        f"**{i}.** {s['title']}\n   _{s['reason']}_\n   🔗 {s['url']}"
        for i, s in enumerate(suggestions, 1)
    ]

    await interaction.channel.send(
        f"🎵 **Rekomendasi untuk {interaction.user.display_name}:**\n\n" + "\n\n".join(lines)
    )

# ─────────────────────────────────────────────
# COMMAND: CLEARHISTORY
# ─────────────────────────────────────────────

@bot.tree.command(name="clearhistory", description="Hapus histori dengar kamu (reset data rekomendasi)")
async def clearhistory_cmd(interaction: discord.Interaction):
    recommender.clear_history(interaction.guild.id, interaction.user.id)
    await interaction.response.send_message(
        "🗑️ Histori musikmu sudah dihapus! Rekomendasi berikutnya akan fresh."
    )

# ─────────────────────────────────────────────
# COMMAND: DEBUG
# ─────────────────────────────────────────────

@bot.tree.command(name="debug", description="Info debug lengkap status bot")
async def debug(interaction: discord.Interaction):
    vc          = interaction.guild.voice_client
    data        = get_guild_data(interaction.guild.id)
    q_size      = data["queue"].qsize()
    np          = data["now_playing"]
    autoplay_on = autoplay_manager.is_enabled(interaction.guild.id)
    history     = recommender.get_history_count(interaction.guild.id, interaction.user.id)

    lines = [
        "**🔧 Debug Info:**",
        f"• FFmpeg:    {'✅ Found' if FFMPEG_PATH else '❌ Not found'}",
        f"• Voice:     {'✅ Connected' if vc else '❌ Not connected'}",
        f"• Playing:   {'✅ Yes' if vc and vc.is_playing() else '❌ No'}",
        f"• Paused:    {'✅ Yes' if vc and vc.is_paused() else '❌ No'}",
        f"• Queue:     {q_size} lagu",
        f"• Loop:      {get_loop_mode(interaction.guild.id).upper()}",
        f"• Autoplay:  {'✅ ON' if autoplay_on else '❌ OFF'}",
        f"• Histori:   {history} lagu (user ini)",
    ]
    if np:
        lines.append(f"• Now:       **{np['title']}** [{platform_label(np.get('platform', '?'))}]")
    if FFMPEG_PATH:
        lines.append(f"• FFmpeg path: `{FFMPEG_PATH}`")

    await interaction.response.send_message("\n".join(lines))

# ─────────────────────────────────────────────
# RUN
# ─────────────────────────────────────────────

# ⚠️ GANTI TOKEN BOT KAMU DI SINI!
bot.run(os.getenv("DISCORD_TOKEN", ""))