"""
main_bot_updated.py
====================
Bot utama yang sudah diintegrasikan dengan:
✅ Autoplay System      (autoplay.py)
✅ Playlist Save System (playlist_manager.py)
✅ Music Recommender    (recommender.py)

🔜 Coming next:
- Aplication untuk pengaktifan bot
- Lavalink Support
- Multi-server Sync

PERUBAHAN DARI VERSI LAMA:
1. Import 3 modul baru di bagian atas
2. Instansiasi manager objects setelah bot dibuat
3. play_next() diupdate: catat histori + trigger autoplay
4. Tambah slash commands baru:
   /autoplay, /playlist, /recommend, /clearhistory
"""

import discord
from discord.ext import commands
import yt_dlp
import asyncio
import time
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# ─────────────────────────────────────────────
# [BARU] Import modul-modul fitur baru
# ─────────────────────────────────────────────
from src.autoplay import AutoplayManager
from src.playlist_manager import PlaylistManager
from src.recommender import MusicRecommender

# Import modul yang sudah ada
from src.spotify_bot import get_track_query, get_playlist_queries
from src.ui_bot import PlayerUI


# ─────────────────────────────────────────────
# SETUP BOT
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

YDL_OPTIONS = {
    'format': 'bestaudio[ext=m4a]/bestaudio/best',
    'default_search': 'ytsearch',
    'quiet': True,
    'no_warnings': True,
    'extract_flat': False,
    'noplaylist': True,
    'force_ipv4': True
}
FFMPEG_OPTIONS = {
    'before_options':
        '-reconnect 1 -reconnect_streamed 1 '
        '-reconnect_delay_max 10 '
        '-reconnect_on_network_error 1 '
        '-reconnect_on_http_error 4xx,5xx '
        '-loglevel panic',
    'options': '-vn -bufsize 512k'
}

# ─────────────────────────────────────────────
# STATE MANAGEMENT
# ─────────────────────────────────────────────
guild_data = {}
loop_modes = {}

# [BARU] Instansiasi manager — SATU instance untuk semua guild
# Karena mereka menyimpan data per-guild_id di dalam dirinya sendiri
autoplay_manager = AutoplayManager()
playlist_manager = PlaylistManager()
recommender = MusicRecommender()

# [BARU] Menyimpan siapa yang terakhir minta putar lagu per guild
# Digunakan untuk mencatat histori rekomendasi ke user yang benar
last_requester: dict[int, int] = {}  # { guild_id: user_id }


def get_loop_mode(guild_id):
    return loop_modes.get(guild_id, "off")

def set_loop_mode(guild_id, mode):
    loop_modes[guild_id] = mode

def get_guild_data(guild_id):
    if guild_id not in guild_data:
        guild_data[guild_id] = {
            "queue": asyncio.Queue(),
            "now_playing": None,
            "start_time": None,
            "duration": None
        }
    return guild_data[guild_id]


# ─────────────────────────────────────────────
# PLAY NEXT — DIUPDATE DENGAN AUTOPLAY & HISTORI
# ─────────────────────────────────────────────

async def play_next(guild, voice_client, channel):
    """
    Memutar lagu berikutnya di queue.

    PERUBAHAN DARI VERSI LAMA:
    1. Setelah queue kosong, cek apakah autoplay aktif
       → jika ya, ambil lagu related dan langsung putar
    2. Setelah lagu mulai, catat ke histori recommender
    """
    data = get_guild_data(guild.id)
    mode = get_loop_mode(guild.id)

    if not voice_client or not voice_client.is_connected():
        return

    # ── Logika Loop ──
    if mode == "song" and data["now_playing"]:
        query = data["now_playing"]["webpage_url"]
    else:
        if data["queue"].empty():
            if mode == "queue" and data["now_playing"]:
                await data["queue"].put(data["now_playing"]["webpage_url"])
            else:
                # ── [BARU] Cek Autoplay sebelum menyerah ──
                if autoplay_manager.is_enabled(guild.id) and data["now_playing"]:
                    last_url = data["now_playing"].get("webpage_url", "")
                    if last_url:
                        print(f"🎵 Queue habis, mencari autoplay untuk guild {guild.id}...")
                        next_url = await autoplay_manager.get_related(guild.id, last_url)

                        if next_url:
                            await data["queue"].put(next_url)
                            # Lanjutkan ke bawah untuk memutar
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

    # ── Fetch & Play ──
    try:
        with yt_dlp.YoutubeDL(YDL_OPTIONS) as ydl:
            info = ydl.extract_info(query, download=False)
            if 'entries' in info:
                info = info['entries'][0]

        data["now_playing"] = info
        data["start_time"] = time.time()
        data["duration"] = info.get("duration", 0)

        # ── [BARU] Catat ke histori recommender ──
        # Siapa yang terakhir request di guild ini?
        requester_id = last_requester.get(guild.id)
        if requester_id:
            recommender.record_play(guild.id, requester_id, info)

        source = discord.FFmpegPCMAudio(
            info['url'],
            executable=FFMPEG_PATH,
            **FFMPEG_OPTIONS
        )

        def after_playing(error):
            if error:
                print(f"Player Error: {error}")
            bot.loop.create_task(play_next(guild, voice_client, channel))

        voice_client.play(source, after=after_playing)

        # Tampilkan indikator autoplay jika sedang aktif
        autoplay_status = " 🔄 *[Autoplay]*" if autoplay_manager.is_enabled(guild.id) else ""

        view = PlayerUI(guild, get_loop_mode, set_loop_mode)
        await channel.send(
            f"🎵 **Now Playing:** {info['title']}{autoplay_status}",
            view=view
        )

    except Exception as e:
        print(f"Error: {e}")
        await channel.send(f"❌ Gagal memutar lagu: {e}")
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
        print(f"❌ Error syncing commands: {e}")

@bot.event
async def on_voice_state_update(member, before, after):
    if member.id == bot.user.id:
        return
    voice_client = member.guild.voice_client
    if voice_client and len(voice_client.channel.members) == 1:
        await voice_client.disconnect()
        # [BARU] Nonaktifkan autoplay saat bot keluar sendiri
        autoplay_manager.disable(member.guild.id)


# ─────────────────────────────────────────────
# COMMAND: PLAY (diupdate untuk catat requester)
# ─────────────────────────────────────────────

@bot.tree.command(name="play", description="Play music from YouTube or Spotify")
async def play(interaction: discord.Interaction, query: str):
    await interaction.response.defer()
    guild = interaction.guild

    if not interaction.user.voice:
        return await interaction.followup.send("❌ Kamu harus join voice channel dulu!")

    # [BARU] Catat siapa yang request untuk histori recommender
    last_requester[guild.id] = interaction.user.id

    vc = guild.voice_client
    if not vc or not vc.is_connected():
        try:
            channel = interaction.user.voice.channel
            if vc:
                await vc.disconnect()
            vc = await channel.connect()
            await asyncio.sleep(1)
        except Exception as e:
            return await interaction.followup.send(f"❌ Error joining channel: {e}")

    data = get_guild_data(guild.id)

    if "open.spotify.com/track" in query:
        spotify_query = get_track_query(query)
        if not spotify_query:
            return await interaction.followup.send("❌ Error mengambil info dari Spotify")
        query = spotify_query

    elif "open.spotify.com/playlist" in query:
        tracks = get_playlist_queries(query)
        if not tracks:
            return await interaction.followup.send("❌ Error mengambil playlist dari Spotify")
        for q in tracks:
            await data["queue"].put(q)
        await interaction.followup.send(f"📀 Playlist ditambahkan: **{len(tracks)} lagu**")
        if not vc.is_playing() and vc.is_connected():
            await play_next(guild, vc, interaction.channel)
        return

    await data["queue"].put(query)
    await interaction.followup.send(f"➕ Ditambahkan ke queue: **{query}**")

    if not vc.is_playing() and vc.is_connected():
        await play_next(guild, vc, interaction.channel)


# ─────────────────────────────────────────────
# [BARU] COMMAND: AUTOPLAY
# ─────────────────────────────────────────────

@bot.tree.command(name="autoplay", description="Toggle autoplay on/off")
async def autoplay_cmd(interaction: discord.Interaction):
    """
    Toggle fitur autoplay.

    Saat aktif: ketika queue habis, bot akan otomatis
    memutar lagu yang mirip dengan lagu terakhir.

    Cara kerja internal:
    → autoplay_manager.toggle() dipanggil
    → Status tersimpan di AutoplayManager._enabled
    → play_next() akan cek is_enabled() setiap kali queue habis
    """
    new_status = autoplay_manager.toggle(interaction.guild.id)
    emoji = "✅" if new_status else "❌"
    status = "ON" if new_status else "OFF"

    await interaction.response.send_message(
        f"{emoji} Autoplay: **{status}**\n"
        f"{'🎵 Bot akan otomatis memutar lagu terkait saat queue habis.' if new_status else '🛑 Autoplay dinonaktifkan.'}"
    )


# ─────────────────────────────────────────────
# [BARU] COMMANDS: PLAYLIST
# ─────────────────────────────────────────────

@bot.tree.command(name="playlist", description="Manage saved playlists")
async def playlist_cmd(
    interaction: discord.Interaction,
    action: str,         # create | delete | add | remove | load | list | show
    name: str = "",      # Nama playlist (opsional untuk 'list')
    index: int = 0       # Index untuk 'remove' (opsional)
):
    """
    Manajemen playlist tersimpan.

    Actions:
    • create <name>         → Buat playlist baru
    • delete <name>         → Hapus playlist
    • add    <name>         → Tambah lagu yang sedang diputar
    • remove <name> <index> → Hapus lagu dari playlist
    • load   <name>         → Muat playlist ke queue
    • list                  → Tampilkan semua playlist
    • show   <name>         → Tampilkan isi playlist

    Contoh:
        /playlist create lofi-vibes
        /playlist add lofi-vibes
        /playlist load lofi-vibes
        /playlist list
    """
    await interaction.response.defer()
    guild_id = interaction.guild.id
    username = str(interaction.user)
    action = action.lower()

    # ── CREATE ──
    if action == "create":
        if not name:
            return await interaction.followup.send("❌ Masukkan nama playlist!")
        success = playlist_manager.create_playlist(guild_id, name, username)
        if success:
            await interaction.followup.send(f"✅ Playlist **{name}** berhasil dibuat!")
        else:
            await interaction.followup.send(f"❌ Playlist **{name}** sudah ada!")

    # ── DELETE ──
    elif action == "delete":
        if not name:
            return await interaction.followup.send("❌ Masukkan nama playlist!")
        success = playlist_manager.delete_playlist(guild_id, name)
        if success:
            await interaction.followup.send(f"🗑️ Playlist **{name}** dihapus!")
        else:
            await interaction.followup.send(f"❌ Playlist **{name}** tidak ditemukan!")

    # ── ADD (tambah lagu yang sedang diputar) ──
    elif action == "add":
        if not name:
            return await interaction.followup.send("❌ Masukkan nama playlist!")

        data = get_guild_data(guild_id)
        now_playing = data.get("now_playing")

        if not now_playing:
            return await interaction.followup.send("❌ Tidak ada lagu yang sedang diputar!")

        # Buat playlist otomatis jika belum ada
        if not playlist_manager.playlist_exists(guild_id, name):
            playlist_manager.create_playlist(guild_id, name, username)

        result = playlist_manager.add_track(guild_id, name, now_playing, username)

        if result == 'ok':
            await interaction.followup.send(
                f"✅ **{now_playing['title']}** ditambahkan ke playlist **{name}**!"
            )
        elif result == 'duplicate':
            await interaction.followup.send(f"⚠️ Lagu ini sudah ada di playlist **{name}**!")
        else:
            await interaction.followup.send(f"❌ Error menambah lagu!")

    # ── REMOVE ──
    elif action == "remove":
        if not name or index < 1:
            return await interaction.followup.send("❌ Contoh: `/playlist remove lofi-vibes 3`")

        success = playlist_manager.remove_track(guild_id, name, index)
        if success:
            await interaction.followup.send(f"🗑️ Lagu #{index} dihapus dari **{name}**!")
        else:
            await interaction.followup.send(f"❌ Index tidak valid atau playlist tidak ditemukan!")

    # ── LOAD (ke queue) ──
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

        await interaction.followup.send(
            f"📂 Memuat playlist **{name}**: **{len(tracks)} lagu** ke queue!"
        )

        # Auto-play jika bot sudah connect dan tidak sedang main
        vc = interaction.guild.voice_client
        if vc and vc.is_connected() and not vc.is_playing():
            await play_next(interaction.guild, vc, interaction.channel)

    # ── LIST ──
    elif action == "list":
        playlists = playlist_manager.list_playlists(guild_id)

        if not playlists:
            return await interaction.followup.send("📋 Belum ada playlist tersimpan!")

        lines = []
        for pl in playlists:
            lines.append(f"• **{pl['name']}** — {pl['track_count']} lagu (by {pl['created_by']})")

        text = "\n".join(lines)
        await interaction.followup.send(f"📋 **Daftar Playlist:**\n{text}")

    # ── SHOW ──
    elif action == "show":
        if not name:
            return await interaction.followup.send("❌ Masukkan nama playlist!")

        tracks = playlist_manager.get_tracks(guild_id, name)

        if tracks is None:
            return await interaction.followup.send(f"❌ Playlist **{name}** tidak ditemukan!")
        if not tracks:
            return await interaction.followup.send(f"⚠️ Playlist **{name}** kosong!")

        lines = [f"{i+1}. {t['title']}" for i, t in enumerate(tracks[:15])]
        text = "\n".join(lines)

        if len(tracks) > 15:
            text += f"\n\n... dan {len(tracks) - 15} lagu lainnya"

        await interaction.followup.send(f"📋 **Playlist '{name}'** ({len(tracks)} lagu):\n{text}")

    else:
        await interaction.followup.send(
            "❌ Action tidak valid!\n"
            "Pilihan: `create` | `delete` | `add` | `remove` | `load` | `list` | `show`"
        )


# ─────────────────────────────────────────────
# [BARU] COMMAND: RECOMMEND
# ─────────────────────────────────────────────

@bot.tree.command(name="recommend", description="Get music recommendations based on your history")
async def recommend_cmd(interaction: discord.Interaction, count: int = 5):
    """
    Tampilkan rekomendasi musik berdasarkan histori dengar user.

    Parameter:
        count : jumlah rekomendasi (1-10, default 5)

    Cara kerja:
    1. Recommender menganalisis histori play user ini
    2. Menemukan artis & genre favorit
    3. Mencari lagu serupa di YouTube
    4. Menampilkan daftar dengan alasan tiap rekomendasi
    """
    await interaction.response.defer()

    count = max(1, min(count, 10))  # Clamp: antara 1 dan 10

    history_count = recommender.get_history_count(
        interaction.guild.id, interaction.user.id
    )

    if history_count == 0:
        note = "*(Belum ada histori, menampilkan lagu populer)*\n\n"
    else:
        note = f"*(Berdasarkan {history_count} lagu yang pernah kamu putar)*\n\n"

    await interaction.followup.send(f"🔍 Sedang mencari rekomendasi untuk **{interaction.user.display_name}**...\n{note}")

    suggestions = await recommender.get_recommendations(
        interaction.guild.id, interaction.user.id, count
    )

    if not suggestions:
        return await interaction.channel.send("❌ Tidak bisa menemukan rekomendasi saat ini.")

    lines = []
    for i, s in enumerate(suggestions, 1):
        lines.append(f"**{i}.** {s['title']}\n   _{s['reason']}_\n   🔗 {s['url']}")

    result = "\n\n".join(lines)

    await interaction.channel.send(
        f"🎵 **Rekomendasi untuk {interaction.user.display_name}:**\n\n{result}"
    )


# ─────────────────────────────────────────────
# [BARU] COMMAND: CLEARHISTORY
# ─────────────────────────────────────────────

@bot.tree.command(name="clearhistory", description="Clear your music listening history")
async def clearhistory_cmd(interaction: discord.Interaction):
    """Hapus histori dengar user (reset data rekomendasi)."""
    recommender.clear_history(interaction.guild.id, interaction.user.id)
    await interaction.response.send_message(
        "🗑️ Histori musikmu sudah dihapus! Rekomendasi berikutnya akan fresh."
    )


# ─────────────────────────────────────────────
# COMMANDS LAMA (tidak berubah)
# ─────────────────────────────────────────────

@bot.tree.command(name="skip", description="Skip current song")
async def skip(interaction: discord.Interaction):
    vc = interaction.guild.voice_client
    if not vc:
        return await interaction.response.send_message("❌ Bot tidak sedang di voice channel")
    if vc.is_playing():
        vc.stop()
        await interaction.response.send_message("⏭️ Skipped!")
    else:
        await interaction.response.send_message("❌ Tidak ada lagu yang sedang diputar")

@bot.tree.command(name="pause", description="Pause current song")
async def pause(interaction: discord.Interaction):
    vc = interaction.guild.voice_client
    if vc and vc.is_playing():
        vc.pause()
        await interaction.response.send_message("⏸️ Paused")
    else:
        await interaction.response.send_message("❌ Tidak ada lagu yang sedang diputar")

@bot.tree.command(name="resume", description="Resume paused song")
async def resume(interaction: discord.Interaction):
    vc = interaction.guild.voice_client
    if vc and vc.is_paused():
        vc.resume()
        await interaction.response.send_message("▶️ Resumed")
    else:
        await interaction.response.send_message("❌ Tidak ada lagu yang di-pause")

@bot.tree.command(name="stop", description="Stop music and clear queue")
async def stop(interaction: discord.Interaction):
    vc = interaction.guild.voice_client
    if not vc:
        return await interaction.response.send_message("❌ Bot tidak sedang di voice channel")

    data = get_guild_data(interaction.guild.id)
    while not data["queue"].empty():
        await data["queue"].get()
    data["now_playing"] = None

    # [BARU] Nonaktifkan autoplay saat stop
    autoplay_manager.disable(interaction.guild.id)

    if vc.is_playing():
        vc.stop()
    await vc.disconnect()
    await interaction.response.send_message("⏹️ Stopped and disconnected")

@bot.tree.command(name="queue", description="Show current queue")
async def show_queue(interaction: discord.Interaction):
    data = get_guild_data(interaction.guild.id)
    if data["queue"].empty():
        return await interaction.response.send_message("📜 Queue kosong")
    items = list(data["queue"]._queue)
    text = "\n".join([f"{i+1}. {q}" for i, q in enumerate(items[:10])])
    total = len(items)
    if total > 10:
        text += f"\n\n... dan {total - 10} lagu lainnya"
    await interaction.response.send_message(f"📜 **Queue ({total} lagu):**\n{text}")

@bot.tree.command(name="nowplaying", description="Show currently playing song")
async def nowplaying(interaction: discord.Interaction):
    data = get_guild_data(interaction.guild.id)
    if not data["now_playing"]:
        return await interaction.response.send_message("❌ Tidak ada lagu yang sedang diputar")
    elapsed = int(time.time() - data["start_time"])
    duration = data["duration"]
    bar_length = 20
    filled = min(int(bar_length * elapsed / duration), bar_length) if duration > 0 else 0
    bar = "█" * filled + "─" * (bar_length - filled)
    elapsed_str = f"{elapsed // 60}:{elapsed % 60:02d}"
    duration_str = f"{duration // 60}:{duration % 60:02d}" if duration else "Live"
    autoplay_info = "\n🔄 *Autoplay aktif*" if autoplay_manager.is_enabled(interaction.guild.id) else ""
    await interaction.response.send_message(
        f"🎵 **Now Playing:**\n"
        f"**{data['now_playing']['title']}**\n"
        f"`{bar}` {elapsed_str} / {duration_str}"
        f"{autoplay_info}"
    )

@bot.tree.command(name="loop", description="Set loop mode: off | song | queue")
async def loop(interaction: discord.Interaction, mode: str):
    mode = mode.lower()
    if mode not in ["off", "song", "queue"]:
        return await interaction.response.send_message("❌ Pilih: off | song | queue")
    set_loop_mode(interaction.guild.id, mode)
    await interaction.response.send_message(f"🔁 Loop mode: **{mode.upper()}**")

@bot.tree.command(name="volume", description="Set volume (1-100)")
async def volume(interaction: discord.Interaction, level: int):
    vc = interaction.guild.voice_client
    if not vc or not vc.source:
        return await interaction.response.send_message("❌ Tidak ada lagu")
    vc.source.volume = level / 100
    await interaction.response.send_message(f"🔊 Volume: {level}%")

@bot.tree.command(name="join", description="Join your voice channel")
async def join(interaction: discord.Interaction):
    if not interaction.user.voice:
        return await interaction.response.send_message("❌ Kamu belum di voice channel!")
    vc = interaction.guild.voice_client
    if vc:
        await vc.move_to(interaction.user.voice.channel)
        await interaction.response.send_message(f"✅ Moved to **{interaction.user.voice.channel.name}**")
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
        autoplay_manager.disable(interaction.guild.id)  # [BARU]
        await vc.disconnect()
        await interaction.response.send_message("👋 Left voice channel")
    else:
        await interaction.response.send_message("❌ Bot tidak sedang di voice channel")

@bot.tree.command(name="debug", description="Show debug info")
async def debug(interaction: discord.Interaction):
    vc = interaction.guild.voice_client
    autoplay_on = autoplay_manager.is_enabled(interaction.guild.id)
    history = recommender.get_history_count(interaction.guild.id, interaction.user.id)

    info = f"""
**🔧 Debug Info:**
• FFmpeg: {'✅ Found' if FFMPEG_PATH else '❌ Not found'}
• Voice Client: {'✅ Connected' if vc else '❌ Not connected'}
• Is Playing: {'✅ Yes' if vc and vc.is_playing() else '❌ No'}
• Autoplay: {'✅ ON' if autoplay_on else '❌ OFF'}
• Your History: {history} lagu
    """
    await interaction.response.send_message(info)


# ─────────────────────────────────────────────
# JALANKAN BOT
# ─────────────────────────────────────────────

# ⚠️ GANTI TOKEN BOT KAMU DI SINI!
bot.run("YOUR_BOT_TOKEN_HERE")