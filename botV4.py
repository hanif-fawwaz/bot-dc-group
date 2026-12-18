"""
main_bot.py  ─  Discord Music Bot (Lavalink Edition)
=====================================================
"""

import discord
from discord.ext import commands
import wavelink
import asyncio
import os

from src.autoplay import AutoplayManager
from src.playlist_manager import PlaylistManager
from src.recommender import MusicRecommender
from src.spotify_bot import get_track_query, get_playlist_queries
from src.ui_bot import PlayerUI
from src.platform_resolver import (
    detect_platform,
    resolve_playlist,
    platform_label,
    SUPPORTED_AUDIO_EXTS,
)

# ─────────────────────────────────────────────────────────────────────────────
# BOT SETUP
# ─────────────────────────────────────────────────────────────────────────────

intents = discord.Intents.default()
intents.message_content = True
intents.voice_states = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)

LAVALINK_HOST     = "localhost"
LAVALINK_PORT     = 2333
LAVALINK_PASSWORD = "youshallnotpass"  # ⚠️ Samakan dengan application.yml!

loop_modes:     dict[int, str]                 = {}
guild_channels: dict[int, discord.TextChannel] = {}
last_requester: dict[int, int]                 = {}

autoplay_manager = AutoplayManager()
playlist_manager = PlaylistManager()
recommender      = MusicRecommender()


def get_loop_mode(guild_id: int) -> str:
    return loop_modes.get(guild_id, "off")

def set_loop_mode(guild_id: int, mode: str) -> None:
    loop_modes[guild_id] = mode


# ─────────────────────────────────────────────────────────────────────────────
# HELPER: CEK LAVALINK
# ─────────────────────────────────────────────────────────────────────────────
# FIX #1: Tambah pengecekan node sebelum connect,
# sehingga error langsung jelas bukan timeout 30 detik.
# ─────────────────────────────────────────────────────────────────────────────

def is_lavalink_connected() -> bool:
    try:
        nodes = list(wavelink.Pool.nodes.values())
        return bool(nodes) and any(
            n.status == wavelink.NodeStatus.CONNECTED for n in nodes
        )
    except Exception:
        return False


# ─────────────────────────────────────────────────────────────────────────────
# HELPER: RESOLVE TRACK
# ─────────────────────────────────────────────────────────────────────────────

async def resolve_track(query: str) -> wavelink.Playable | None:
    try:
        platform = detect_platform(query)

        if platform == "local_file":
            if not os.path.isfile(query):
                return None
            tracks = await wavelink.Playable.search(f"file://{os.path.abspath(query)}")
            return tracks[0] if tracks else None

        if query.startswith(("http://", "https://", "file://")):
            result = await wavelink.Playable.search(query)
            if isinstance(result, wavelink.Playlist):
                return result.tracks[0] if result.tracks else None
            return result[0] if result else None

        # Keyword search → pakai "ytsearch:" prefix eksplisit
        # agar Lavalink tahu pakai YouTube plugin, bukan source bawaan
        tracks = await wavelink.Playable.search(f"ytsearch:{query}")
        return tracks[0] if tracks else None

    except Exception as e:
        print(f"[resolve_track] Error: {e}")
        return None


# ─────────────────────────────────────────────────────────────────────────────
# HELPER: ENSURE PLAYER
# ─────────────────────────────────────────────────────────────────────────────
# FIX #2: Cek Lavalink dulu sebelum connect, tambah self_deaf=True.
# Fungsi ini hanya boleh dipanggil SETELAH interaction.response.defer()!
# ─────────────────────────────────────────────────────────────────────────────

async def ensure_player(interaction: discord.Interaction) -> wavelink.Player | None:
    if not is_lavalink_connected():
        await interaction.followup.send(
            "❌ Lavalink belum terhubung!\n"
            "Pastikan `java -jar Lavalink.jar` sudah jalan terlebih dahulu."
        )
        return None

    if not interaction.user.voice:
        await interaction.followup.send("❌ Kamu harus join voice channel dulu!")
        return None

    guild  = interaction.guild
    player = guild.voice_client

    if not player or not isinstance(player, wavelink.Player):
        try:
            player = await interaction.user.voice.channel.connect(
                cls=wavelink.Player,
                # self_deaf=True,
            )
            guild_channels[guild.id] = interaction.channel
        except wavelink.ChannelTimeoutException:
            await interaction.followup.send(
                "❌ Timeout saat connect ke voice channel!\n"
                "Coba `/join` sekali lagi, atau restart Lavalink & bot."
            )
            return None
        except Exception as e:
            await interaction.followup.send(f"❌ Error join channel: `{e}`")
            return None

    guild_channels[guild.id] = interaction.channel
    return player


# ─────────────────────────────────────────────────────────────────────────────
# EVENTS
# ─────────────────────────────────────────────────────────────────────────────

@bot.event
async def on_ready():
    print(f"✅ Bot online  : {bot.user}")
    try:
        node = wavelink.Node(
            uri=f"http://{LAVALINK_HOST}:{LAVALINK_PORT}",
            password=LAVALINK_PASSWORD,
            inactive_player_timeout=None,  # ← tambahkan ini
        )
        await wavelink.Pool.connect(client=bot, nodes=[node])
        print(f"✅ Lavalink    : {LAVALINK_HOST}:{LAVALINK_PORT}")
    except Exception as e:
        print(f"❌ Lavalink gagal connect: {e}")

    try:
        synced = await bot.tree.sync()
        print(f"✅ Slash cmds  : {len(synced)} synced")
    except Exception as e:
        print(f"❌ Sync error  : {e}")


@bot.event
async def on_wavelink_node_ready(payload: wavelink.NodeReadyEventPayload):
    print(f"✅ Lavalink node ready | session: {payload.session_id} | resumed: {payload.resumed}")


@bot.event
async def on_wavelink_track_start(payload: wavelink.TrackStartEventPayload):
    player:  wavelink.Player   = payload.player
    track:   wavelink.Playable = payload.track
    guild_id = player.guild.id
    channel  = guild_channels.get(guild_id)
    if not channel:
        return

    requester_id = last_requester.get(guild_id)
    if requester_id:
        info = {
            "title":       track.title,
            "webpage_url": track.uri or track.identifier,
            "uploader":    getattr(track, "author", "Unknown"),
            "duration":    track.length // 1000,
        }
        recommender.record_play(guild_id, requester_id, info)

    autoplay_badge = " 🔄 *[Autoplay]*" if autoplay_manager.is_enabled(guild_id) else ""
    view  = PlayerUI(player.guild, get_loop_mode, set_loop_mode)
    mins  = track.length // 60000
    secs  = (track.length // 1000) % 60
    await channel.send(
        f"🎵 **Now Playing:** {track.title}{autoplay_badge}\n"
        f"⏱️ Durasi: {mins}:{secs:02d}",
        view=view
    )


@bot.event
async def on_wavelink_track_end(payload: wavelink.TrackEndEventPayload):
    """
    FIX #3: Versi lama memakai string untuk cek payload.reason,
    padahal wavelink 3.x menggunakan ENUM wavelink.TrackEndReason.
    Ini menyebabkan logika loop/autoplay tidak pernah berjalan!
    """
    player:  wavelink.Player = payload.player
    guild_id = player.guild.id
    channel  = guild_channels.get(guild_id)
    mode     = get_loop_mode(guild_id)

    # FIX #3: Enum, bukan string!
    if payload.reason not in (
        wavelink.TrackEndReason.FINISHED,
        wavelink.TrackEndReason.LOAD_FAILED,
    ):
        return

    # Loop Song
    if mode == "song" and payload.track:
        track = await resolve_track(payload.track.uri or payload.track.identifier)
        if track:
            await player.play(track)
            return

    # Queue kosong
    if player.queue.is_empty:
        if mode == "queue" and payload.track:
            track = await resolve_track(payload.track.uri or payload.track.identifier)
            if track:
                player.queue.put(track)

        elif autoplay_manager.is_enabled(guild_id) and payload.track:
            last_uri = payload.track.uri or ""
            if last_uri:
                next_url = await autoplay_manager.get_related(guild_id, last_uri)
                if next_url:
                    track = await resolve_track(next_url)
                    if track:
                        player.queue.put(track)
                    else:
                        if channel:
                            await channel.send("✅ Queue habis! (Autoplay: track tidak bisa di-load)")
                        return
                else:
                    if channel:
                        await channel.send("✅ Queue habis! (Autoplay tidak menemukan lagu terkait)")
                    return
        else:
            if channel:
                await channel.send("✅ Queue habis!")
            return

    if not player.queue.is_empty:
        await player.play(player.queue.get())


@bot.event
async def on_voice_state_update(member: discord.Member, before, after):
    # Abaikan event dari bot sendiri
    if member.id == bot.user.id:
        return

    guild  = member.guild
    vc     = guild.voice_client

    if not vc or not isinstance(vc, wavelink.Player):
        return

    # Tunggu sebentar dulu sebelum cek — beri waktu Discord sync member list
    await asyncio.sleep(1)

    # Cek ulang setelah delay (vc bisa sudah None kalau disconnect)
    vc = guild.voice_client
    if not vc or not isinstance(vc, wavelink.Player):
        return

    # Hitung member manusia (bukan bot) di channel
    human_members = [m for m in vc.channel.members if not m.bot]

    if len(human_members) == 0:
        # Tidak ada manusia tersisa → disconnect
        autoplay_manager.disable(guild.id)
        await vc.disconnect()


# ─────────────────────────────────────────────────────────────────────────────
# MESSAGE EVENT
# ─────────────────────────────────────────────────────────────────────────────

@bot.event
async def on_message(message: discord.Message):
    await bot.process_commands(message)

    if message.author.bot or not message.attachments:
        return

    audio_attachments = [
        a for a in message.attachments
        if any(a.filename.lower().endswith(ext) for ext in SUPPORTED_AUDIO_EXTS)
    ]
    if not audio_attachments:
        return
    if not message.author.voice:
        return await message.channel.send("❌ Join voice channel dulu untuk memutar file!")
    if not is_lavalink_connected():
        return await message.channel.send("❌ Lavalink belum terhubung!")

    guild  = message.guild
    player = guild.voice_client

    if not player or not isinstance(player, wavelink.Player):
        try:
            player = await message.author.voice.channel.connect(
                cls=wavelink.Player,
                self_deaf=True,
            )
            guild_channels[guild.id] = message.channel
        except Exception as e:
            return await message.channel.send(f"❌ Gagal join channel: {e}")

    added = []
    for attachment in audio_attachments:
        track = await resolve_track(attachment.url)
        if track:
            if player.playing:
                player.queue.put(track)
            else:
                await player.play(track)
            added.append(attachment.filename)

    if added:
        names = ", ".join(f"**{n}**" for n in added)
        await message.channel.send(f"📎 Ditambahkan ke queue: {names}")


# ─────────────────────────────────────────────────────────────────────────────
# COMMAND: /play
# ─────────────────────────────────────────────────────────────────────────────

@bot.tree.command(name="play", description="Play musik dari YouTube, Spotify, SoundCloud, atau keyword")
async def play(interaction: discord.Interaction, query: str):
    await interaction.response.defer()

    last_requester[interaction.guild.id] = interaction.user.id
    player = await ensure_player(interaction)
    if not player:
        return

    platform = detect_platform(query)

    if platform == "spotify_track":
        search_query = get_track_query(query)
        if not search_query:
            return await interaction.followup.send("❌ Gagal ambil info dari Spotify")
        query    = search_query
        platform = "search"

    elif platform in ("spotify_pl", "spotify_album"):
        tracks_queries = get_playlist_queries(query)
        if not tracks_queries:
            return await interaction.followup.send("❌ Gagal ambil playlist dari Spotify")
        count = 0
        for q in tracks_queries:
            track = await resolve_track(q)
            if track:
                player.queue.put(track)
                count += 1
        await interaction.followup.send(f"🟢 **Spotify** — Ditambahkan **{count} lagu** ke queue")
        if not player.playing and not player.queue.is_empty:
            await player.play(player.queue.get())
        return

    elif platform == "soundcloud" and "/sets/" in query:
        tracks_urls = resolve_playlist(query, platform)
        if not tracks_urls:
            return await interaction.followup.send("❌ Gagal ambil playlist SoundCloud")
        count = 0
        for url in tracks_urls:
            track = await resolve_track(url)
            if track:
                player.queue.put(track)
                count += 1
        await interaction.followup.send(f"🟠 **SoundCloud** — Ditambahkan **{count} lagu** ke queue")
        if not player.playing and not player.queue.is_empty:
            await player.play(player.queue.get())
        return

    elif platform == "youtube" and ("list=" in query or "/playlist" in query):
        tracks_urls = resolve_playlist(query, platform)
        if not tracks_urls:
            return await interaction.followup.send("❌ Gagal ambil playlist YouTube")
        count = 0
        for url in tracks_urls:
            track = await resolve_track(url)
            if track:
                player.queue.put(track)
                count += 1
        await interaction.followup.send(f"▶️ **YouTube** — Ditambahkan **{count} lagu** ke queue")
        if not player.playing and not player.queue.is_empty:
            await player.play(player.queue.get())
        return

    track = await resolve_track(query)
    if not track:
        return await interaction.followup.send(f"❌ Tidak ditemukan: `{query}`")

    label = platform_label(platform)
    if player.playing:
        player.queue.put(track)
        await interaction.followup.send(f"➕ Ditambahkan ke queue [{label}]: **{track.title}**")
    else:
        await player.play(track)
        await interaction.followup.send(f"▶️ Memutar [{label}]: **{track.title}**")


# ─────────────────────────────────────────────────────────────────────────────
# COMMAND: /playfile
# ─────────────────────────────────────────────────────────────────────────────

@bot.tree.command(name="playfile", description="Putar file audio lokal dari path")
async def playfile(interaction: discord.Interaction, path: str):
    await interaction.response.defer()

    if path.startswith("file://"):
        path = path[7:]

    _, ext = os.path.splitext(path.lower())
    if ext not in SUPPORTED_AUDIO_EXTS:
        return await interaction.followup.send(
            f"❌ Format tidak didukung. Didukung: `{', '.join(SUPPORTED_AUDIO_EXTS)}`"
        )
    if not os.path.isfile(path):
        return await interaction.followup.send(f"❌ File tidak ditemukan:\n`{path}`")

    player = await ensure_player(interaction)
    if not player:
        return

    track = await resolve_track(f"file://{os.path.abspath(path)}")
    if not track:
        return await interaction.followup.send("❌ Lavalink tidak bisa load file ini")

    if player.playing:
        player.queue.put(track)
        await interaction.followup.send(f"📁 Ditambahkan ke queue: **{os.path.basename(path)}**")
    else:
        await player.play(track)
        await interaction.followup.send(f"📁 Memutar: **{os.path.basename(path)}**")


# ─────────────────────────────────────────────────────────────────────────────
# COMMAND: /skip /pause /resume /stop
# ─────────────────────────────────────────────────────────────────────────────
# FIX #4: player.skip() tidak ada di wavelink 3.x.
# Cara benar: player.stop() lalu ambil track berikutnya dari queue manual.
# ─────────────────────────────────────────────────────────────────────────────

@bot.tree.command(name="skip", description="Skip lagu saat ini")
async def skip(interaction: discord.Interaction):
    player = interaction.guild.voice_client
    if not isinstance(player, wavelink.Player):
        return await interaction.response.send_message("❌ Bot tidak di voice channel")
    if not player.playing:
        return await interaction.response.send_message("❌ Tidak ada lagu yang diputar")

    # FIX #4: stop dulu, lalu play berikutnya
    old_title = player.current.title if player.current else "?"
    await player.stop()

    if not player.queue.is_empty:
        await player.play(player.queue.get())
        await interaction.response.send_message(f"⏭️ Skipped **{old_title}**")
    else:
        await interaction.response.send_message(f"⏭️ Skipped **{old_title}** — queue habis")


@bot.tree.command(name="pause", description="Pause lagu saat ini")
async def pause(interaction: discord.Interaction):
    player = interaction.guild.voice_client
    if not isinstance(player, wavelink.Player) or not player.playing:
        return await interaction.response.send_message("❌ Tidak ada lagu yang diputar")
    if player.paused:
        return await interaction.response.send_message("❌ Sudah di-pause")
    await player.pause(True)
    await interaction.response.send_message("⏸️ Paused")


@bot.tree.command(name="resume", description="Resume lagu yang di-pause")
async def resume(interaction: discord.Interaction):
    player = interaction.guild.voice_client
    if not isinstance(player, wavelink.Player) or not player.paused:
        return await interaction.response.send_message("❌ Tidak ada lagu yang di-pause")
    await player.pause(False)
    await interaction.response.send_message("▶️ Resumed")


@bot.tree.command(name="stop", description="Stop musik dan clear queue")
async def stop(interaction: discord.Interaction):
    player = interaction.guild.voice_client
    if not isinstance(player, wavelink.Player):
        return await interaction.response.send_message("❌ Bot tidak di voice channel")
    player.queue.clear()
    autoplay_manager.disable(interaction.guild.id)
    await player.stop()
    await player.disconnect()
    await interaction.response.send_message("⏹️ Stopped dan disconnected")


# ─────────────────────────────────────────────────────────────────────────────
# COMMAND: /seek
# ─────────────────────────────────────────────────────────────────────────────

@bot.tree.command(name="seek", description="Loncat ke detik tertentu (contoh: 90 = 1:30)")
async def seek(interaction: discord.Interaction, seconds: int):
    player = interaction.guild.voice_client
    if not isinstance(player, wavelink.Player) or not player.current:
        return await interaction.response.send_message("❌ Tidak ada lagu yang diputar")

    track_len_s = player.current.length // 1000
    if seconds < 0 or seconds > track_len_s:
        return await interaction.response.send_message(
            f"❌ Posisi tidak valid! Durasi lagu: {track_len_s // 60}:{track_len_s % 60:02d}"
        )

    await player.seek(seconds * 1000)
    await interaction.response.send_message(f"⏩ Meloncat ke **{seconds // 60}:{seconds % 60:02d}**")


# ─────────────────────────────────────────────────────────────────────────────
# COMMAND: /queue
# ─────────────────────────────────────────────────────────────────────────────

@bot.tree.command(name="queue", description="Tampilkan antrian lagu saat ini")
async def show_queue(interaction: discord.Interaction):
    player = interaction.guild.voice_client
    if not isinstance(player, wavelink.Player) or player.queue.is_empty:
        return await interaction.response.send_message("📜 Queue kosong")

    items = list(player.queue)
    lines = []
    for i, track in enumerate(items[:10], 1):
        title = track.title[:60] + "…" if len(track.title) > 60 else track.title
        dur   = f"{track.length // 60000}:{(track.length // 1000) % 60:02d}"
        lines.append(f"`{i}.` **{title}** `[{dur}]`")

    total  = len(items)
    text   = "\n".join(lines)
    if total > 10:
        text += f"\n\n… dan **{total - 10}** lagu lainnya"

    np_str = f"▶️ **Sekarang:** {player.current.title}\n\n" if player.current else ""
    await interaction.response.send_message(f"{np_str}📜 **Queue ({total} lagu):**\n{text}")


# ─────────────────────────────────────────────────────────────────────────────
# COMMAND: /nowplaying
# ─────────────────────────────────────────────────────────────────────────────

@bot.tree.command(name="nowplaying", description="Lagu yang sedang diputar + progress bar")
async def nowplaying(interaction: discord.Interaction):
    player = interaction.guild.voice_client
    if not isinstance(player, wavelink.Player) or not player.current:
        return await interaction.response.send_message("❌ Tidak ada lagu yang diputar")

    track    = player.current
    elapsed  = player.position // 1000
    duration = track.length // 1000

    bar_len  = 20
    filled   = min(int(bar_len * elapsed / duration), bar_len) if duration > 0 else 0
    bar      = "█" * filled + "─" * (bar_len - filled)

    def fmt(s: int) -> str:
        return f"{s // 60}:{s % 60:02d}"

    paused_str   = " *(paused)*" if player.paused else ""
    loop_str     = f"🔁 Loop: **{get_loop_mode(interaction.guild.id).upper()}**"
    autoplay_str = "\n🔄 *Autoplay aktif*" if autoplay_manager.is_enabled(interaction.guild.id) else ""

    await interaction.response.send_message(
        f"🎵 **Now Playing{paused_str}:**\n"
        f"**{track.title}**\n"
        f"👤 {getattr(track, 'author', 'Unknown')}\n"
        f"`{bar}` {fmt(elapsed)} / {fmt(duration) if duration else 'Live'}\n"
        f"{loop_str}{autoplay_str}"
    )


# ─────────────────────────────────────────────────────────────────────────────
# COMMAND: /join /leave
# ─────────────────────────────────────────────────────────────────────────────

@bot.tree.command(name="join", description="Join voice channel kamu")
async def join(interaction: discord.Interaction):
    await interaction.response.defer()

    if not interaction.user.voice:
        return await interaction.followup.send("❌ Kamu belum di voice channel!")

    if not is_lavalink_connected():
        return await interaction.followup.send(
            "❌ Lavalink belum terhubung!\n"
            "Pastikan `java -jar Lavalink.jar` sudah jalan."
        )

    player = interaction.guild.voice_client
    try:
        if player and isinstance(player, wavelink.Player):
            await player.move_to(interaction.user.voice.channel)
            await interaction.followup.send(f"✅ Pindah ke **{interaction.user.voice.channel.name}**")
        else:
            player = await interaction.user.voice.channel.connect(
                cls=wavelink.Player,
                # self_deaf=True,
            )
            guild_channels[interaction.guild.id] = interaction.channel
            await interaction.followup.send(f"✅ Joined **{interaction.user.voice.channel.name}**")
    except wavelink.ChannelTimeoutException:
        await interaction.followup.send(
            "❌ Timeout connect ke voice channel!\n"
            "Coba lagi, atau restart Lavalink & bot."
        )
    except Exception as e:
        await interaction.followup.send(f"❌ Error: `{e}`")


@bot.tree.command(name="leave", description="Leave voice channel")
async def leave(interaction: discord.Interaction):
    player = interaction.guild.voice_client
    if isinstance(player, wavelink.Player):
        autoplay_manager.disable(interaction.guild.id)
        await player.disconnect()
        await interaction.response.send_message("👋 Left voice channel")
    else:
        await interaction.response.send_message("❌ Bot tidak di voice channel")


# ─────────────────────────────────────────────────────────────────────────────
# COMMAND: /remove /volume /loop
# ─────────────────────────────────────────────────────────────────────────────

@bot.tree.command(name="remove", description="Hapus lagu dari queue berdasarkan nomor urut")
async def remove(interaction: discord.Interaction, index: int):
    player = interaction.guild.voice_client
    if not isinstance(player, wavelink.Player) or player.queue.is_empty:
        return await interaction.response.send_message("❌ Queue kosong")

    items = list(player.queue)
    if index < 1 or index > len(items):
        return await interaction.response.send_message(
            f"❌ Index tidak valid! Queue punya {len(items)} lagu."
        )

    removed_track = items.pop(index - 1)
    player.queue.clear()
    for t in items:
        player.queue.put(t)

    await interaction.response.send_message(f"🗑️ Dihapus: **{removed_track.title}**")


@bot.tree.command(name="volume", description="Set volume (1–100)")
async def volume(interaction: discord.Interaction, level: int):
    player = interaction.guild.voice_client
    if not isinstance(player, wavelink.Player):
        return await interaction.response.send_message("❌ Bot tidak di voice channel")
    level = max(1, min(100, level))
    await player.set_volume(level)
    await interaction.response.send_message(f"🔊 Volume: **{level}%**")


@bot.tree.command(name="loop", description="Set loop mode: off | song | queue")
async def loop(interaction: discord.Interaction, mode: str):
    mode = mode.lower()
    if mode not in ("off", "song", "queue"):
        return await interaction.response.send_message("❌ Pilih: `off` | `song` | `queue`")
    set_loop_mode(interaction.guild.id, mode)
    emoji = {"off": "➡️", "song": "🔂", "queue": "🔁"}[mode]
    await interaction.response.send_message(f"{emoji} Loop: **{mode.upper()}**")


# ─────────────────────────────────────────────────────────────────────────────
# COMMAND: /filter
# ─────────────────────────────────────────────────────────────────────────────
# FIX #5: Format wavelink.Equalizer yang benar untuk wavelink 3.x.
# ─────────────────────────────────────────────────────────────────────────────

@bot.tree.command(name="filter", description="Filter audio: normal | bassboost | nightcore | vaporwave")
async def filter_cmd(interaction: discord.Interaction, preset: str):
    player = interaction.guild.voice_client
    if not isinstance(player, wavelink.Player):
        return await interaction.response.send_message("❌ Bot tidak di voice channel")

    preset = preset.lower()

    if preset == "normal":
        await player.set_filters(wavelink.Filters())
        return await interaction.response.send_message("🎵 Filter: **Normal** (reset)")

    elif preset == "bassboost":
        filters = wavelink.Filters()
        # FIX #5: Gunakan wavelink.Equalizer object
        eq = wavelink.Equalizer(
            bands=[
                {"band": 0, "gain": 0.6},
                {"band": 1, "gain": 0.7},
                {"band": 2, "gain": 0.8},
                {"band": 3, "gain": 0.55},
                {"band": 4, "gain": 0.25},
            ]
        )
        filters.equalizer = eq
        await player.set_filters(filters)
        return await interaction.response.send_message("🔊 Filter: **Bass Boost**")

    elif preset == "nightcore":
        filters = wavelink.Filters()
        filters.timescale.set(speed=1.25, pitch=1.3, rate=1.0)
        await player.set_filters(filters)
        return await interaction.response.send_message("⚡ Filter: **Nightcore**")

    elif preset == "vaporwave":
        filters = wavelink.Filters()
        filters.timescale.set(speed=0.8, pitch=0.85, rate=1.0)
        await player.set_filters(filters)
        return await interaction.response.send_message("🌊 Filter: **Vaporwave**")

    else:
        await interaction.response.send_message(
            "❌ Preset tidak dikenal!\n"
            "Pilihan: `normal` | `bassboost` | `nightcore` | `vaporwave`"
        )


# ─────────────────────────────────────────────────────────────────────────────
# COMMAND: /autoplay
# ─────────────────────────────────────────────────────────────────────────────

@bot.tree.command(name="autoplay", description="Toggle autoplay on/off")
async def autoplay_cmd(interaction: discord.Interaction):
    new_status = autoplay_manager.toggle(interaction.guild.id)
    emoji  = "✅" if new_status else "❌"
    status = "ON" if new_status else "OFF"
    desc   = (
        "Bot akan otomatis memutar lagu terkait saat queue habis."
        if new_status else "Autoplay dinonaktifkan."
    )
    await interaction.response.send_message(f"{emoji} Autoplay: **{status}**\n{desc}")


# ─────────────────────────────────────────────────────────────────────────────
# COMMAND: /playlist
# ─────────────────────────────────────────────────────────────────────────────

@bot.tree.command(name="playlist", description="Kelola playlist: create|delete|add|remove|load|list|show")
async def playlist_cmd(
    interaction: discord.Interaction,
    action: str,
    name:  str  = "",
    index: int  = 0,
):
    await interaction.response.defer()
    guild_id = interaction.guild.id
    username = str(interaction.user)
    action   = action.lower()

    if action == "create":
        if not name:
            return await interaction.followup.send("❌ Masukkan nama playlist!")
        ok = playlist_manager.create_playlist(guild_id, name, username)
        await interaction.followup.send(
            f"✅ Playlist **{name}** dibuat!" if ok else f"❌ Playlist **{name}** sudah ada!"
        )

    elif action == "delete":
        if not name:
            return await interaction.followup.send("❌ Masukkan nama playlist!")
        ok = playlist_manager.delete_playlist(guild_id, name)
        await interaction.followup.send(
            f"🗑️ Playlist **{name}** dihapus!" if ok else f"❌ Playlist **{name}** tidak ditemukan!"
        )

    elif action == "add":
        player = interaction.guild.voice_client
        if not isinstance(player, wavelink.Player) or not player.current:
            return await interaction.followup.send("❌ Tidak ada lagu yang sedang diputar!")
        if not name:
            return await interaction.followup.send("❌ Masukkan nama playlist!")
        track = player.current
        if not playlist_manager.playlist_exists(guild_id, name):
            playlist_manager.create_playlist(guild_id, name, username)
        info   = {"title": track.title, "webpage_url": track.uri or track.identifier}
        result = playlist_manager.add_track(guild_id, name, info, username)
        msgs   = {
            "ok":        f"✅ **{track.title}** ditambahkan ke **{name}**!",
            "duplicate": f"⚠️ Lagu ini sudah ada di **{name}**!",
        }
        await interaction.followup.send(msgs.get(result, "❌ Error menambah lagu!"))

    elif action == "remove":
        if not name or index < 1:
            return await interaction.followup.send("❌ Contoh: `/playlist remove nama-playlist 3`")
        ok = playlist_manager.remove_track(guild_id, name, index)
        await interaction.followup.send(
            f"🗑️ Lagu #{index} dihapus dari **{name}**!" if ok else "❌ Index tidak valid!"
        )

    elif action == "load":
        if not name:
            return await interaction.followup.send("❌ Masukkan nama playlist!")
        tracks_data = playlist_manager.get_tracks(guild_id, name)
        if tracks_data is None:
            return await interaction.followup.send(f"❌ Playlist **{name}** tidak ditemukan!")
        if not tracks_data:
            return await interaction.followup.send(f"⚠️ Playlist **{name}** kosong!")
        player = await ensure_player(interaction)
        if not player:
            return
        count = 0
        for t in tracks_data:
            track = await resolve_track(t["url"])
            if track:
                player.queue.put(track)
                count += 1
        await interaction.followup.send(f"📂 Memuat **{name}**: **{count} lagu** ke queue!")
        if not player.playing and not player.queue.is_empty:
            await player.play(player.queue.get())

    elif action == "list":
        playlists = playlist_manager.list_playlists(guild_id)
        if not playlists:
            return await interaction.followup.send("📋 Belum ada playlist tersimpan!")
        lines = [
            f"• **{pl['name']}** — {pl['track_count']} lagu (by {pl['created_by']})"
            for pl in playlists
        ]
        await interaction.followup.send("📋 **Playlist Tersimpan:**\n" + "\n".join(lines))

    elif action == "show":
        if not name:
            return await interaction.followup.send("❌ Masukkan nama playlist!")
        tracks_data = playlist_manager.get_tracks(guild_id, name)
        if tracks_data is None:
            return await interaction.followup.send(f"❌ Playlist **{name}** tidak ditemukan!")
        if not tracks_data:
            return await interaction.followup.send(f"⚠️ Playlist **{name}** kosong!")
        lines = [f"{i+1}. {t['title']}" for i, t in enumerate(tracks_data[:15])]
        text  = "\n".join(lines)
        if len(tracks_data) > 15:
            text += f"\n\n… dan {len(tracks_data) - 15} lagu lainnya"
        await interaction.followup.send(f"📋 **{name}** ({len(tracks_data)} lagu):\n{text}")

    else:
        await interaction.followup.send(
            "❌ Action tidak valid!\n"
            "Pilihan: `create` | `delete` | `add` | `remove` | `load` | `list` | `show`"
        )


# ─────────────────────────────────────────────────────────────────────────────
# COMMAND: /recommend /clearhistory
# ─────────────────────────────────────────────────────────────────────────────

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


@bot.tree.command(name="clearhistory", description="Hapus histori dengar kamu")
async def clearhistory_cmd(interaction: discord.Interaction):
    recommender.clear_history(interaction.guild.id, interaction.user.id)
    await interaction.response.send_message(
        "🗑️ Histori musikmu sudah dihapus! Rekomendasi berikutnya akan fresh."
    )


# ─────────────────────────────────────────────────────────────────────────────
# COMMAND: /debug
# ─────────────────────────────────────────────────────────────────────────────

@bot.tree.command(name="debug", description="Info debug lengkap status bot dan Lavalink")
async def debug(interaction: discord.Interaction):
    player  = interaction.guild.voice_client
    is_wl   = isinstance(player, wavelink.Player)
    history = recommender.get_history_count(interaction.guild.id, interaction.user.id)

    try:
        nodes    = list(wavelink.Pool.nodes.values())
        node_str = f"✅ {len(nodes)} node(s) | {[n.status.name for n in nodes]}"
    except Exception:
        node_str = "❌ Tidak ada node"

    lines = [
        "**🔧 Debug Info (Lavalink Edition):**",
        f"• Lavalink   : {node_str}",
        f"• Voice      : {'✅ Connected' if is_wl and player.connected else '❌ Not connected'}",
        f"• Playing    : {'✅ Yes' if is_wl and player.playing else '❌ No'}",
        f"• Paused     : {'✅ Yes' if is_wl and player.paused else '❌ No'}",
        f"• Queue      : {player.queue.count if is_wl else 0} lagu",
        f"• Volume     : {player.volume if is_wl else 'N/A'}%",
        f"• Loop       : {get_loop_mode(interaction.guild.id).upper()}",
        f"• Autoplay   : {'✅ ON' if autoplay_manager.is_enabled(interaction.guild.id) else '❌ OFF'}",
        f"• Histori    : {history} lagu (user ini)",
    ]
    if is_wl and player.current:
        pos = player.position // 1000
        dur = player.current.length // 1000
        lines.append(
            f"• Now        : **{player.current.title}** "
            f"[{pos // 60}:{pos % 60:02d} / {dur // 60}:{dur % 60:02d}]"
        )
    await interaction.response.send_message("\n".join(lines))


# ─────────────────────────────────────────────────────────────────────────────
# GLOBAL ERROR HANDLER
# ─────────────────────────────────────────────────────────────────────────────
# FIX #6: Tambah global error handler agar error apapun tidak
# menyebabkan "The application did not respond" tanpa pesan.
# ─────────────────────────────────────────────────────────────────────────────

@bot.tree.error
async def on_app_command_error(
    interaction: discord.Interaction,
    error: discord.app_commands.AppCommandError,
):
    msg = f"❌ Terjadi error: `{error}`"
    try:
        if not interaction.response.is_done():
            await interaction.response.send_message(msg, ephemeral=True)
        else:
            await interaction.followup.send(msg, ephemeral=True)
    except Exception:
        pass
    print(f"[Command Error] {error}")


# ─────────────────────────────────────────────────────────────────────────────
# RUN
# ─────────────────────────────────────────────────────────────────────────────

bot.run(os.getenv("DISCORD_TOKEN", ""))