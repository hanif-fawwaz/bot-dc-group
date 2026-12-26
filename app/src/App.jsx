import React, { useEffect, useRef, useState } from "react";
import { invoke } from "@tauri-apps/api/core";
import {
  Activity,
  ArrowLeft,
  ArrowUpToLine,
  BarChart2,
  BookOpen,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  ChevronUp,
  ExternalLink,
  Folder,
  FolderPlus,
  Home,
  ImagePlus,
  Pause,
  Play,
  Plus,
  Power,
  Repeat,
  Search,
  Shield,
  Shuffle,
  Trash2,
  Upload,
  Volume2,
  X,
} from "lucide-react";

const YT_MUSIC_PICKS = [
  { id: "ytm-1", title: "Resonance", artist: "HOME", source: "YT Music", duration: "03:32", seconds: 212 },
  { id: "ytm-2", title: "Nightcall", artist: "Kavinsky", source: "YT Music", duration: "04:18", seconds: 258 },
  { id: "ytm-3", title: "After Dark", artist: "Mr.Kitty", source: "YT Music", duration: "04:19", seconds: 259 },
  { id: "ytm-4", title: "Instant Crush", artist: "Daft Punk", source: "YT Music", duration: "05:37", seconds: 337 },
];

const YT_MUSIC_RECOMMENDATIONS = [
  { id: "rec-1", title: "Tech Noir", artist: "Gunship", source: "YT Music", reason: "Mirip dengan Midnight City", duration: "04:57", seconds: 297 },
  { id: "rec-2", title: "Running in the Night", artist: "FM-84", source: "YT Music", reason: "Satu genre Synthwave", duration: "04:30", seconds: 270 },
  { id: "rec-3", title: "Sunset", artist: "The Midnight", source: "YT Music", reason: "Sering diputar setelah M83", duration: "04:35", seconds: 275 },
  { id: "rec-4", title: "A Real Hero", artist: "College & Electric Youth", source: "YT Music", reason: "Radio YT Music", duration: "04:27", seconds: 267 },
];

const INITIAL_PLAYLISTS = [
  { id: "pl-1", name: "Chill Lo-Fi Study", cover: null, tracks: YT_MUSIC_PICKS.slice(0, 2) },
  { id: "pl-2", name: "Gaming Synthwave Mix", cover: null, tracks: YT_MUSIC_PICKS.slice(1, 4) },
  { id: "pl-3", name: "Late Night Acoustic", cover: null, tracks: [YT_MUSIC_RECOMMENDATIONS[3]] },
];

const SEARCH_MIXES = [
  { id: "mix-1", title: "Synthwave Night Mix", sub: "M83, Kavinsky, Gunship", count: 4 },
  { id: "mix-2", title: "Focus & Lo-Fi Mix", sub: "HOME, College, FM-84", count: 4 },
  { id: "mix-3", title: "Late Night Drive", sub: "Mr.Kitty, The Midnight", count: 3 },
  { id: "mix-4", title: "Electronic Essentials", sub: "Daft Punk & friends", count: 3 },
];

const TOP_10_SAMPLE = [
  { id: "top-1", title: "Midnight City", artist: "M83", source: "YT Music", duration: "03:54", seconds: 234 },
  { id: "top-2", title: "After Dark", artist: "Mr.Kitty", source: "YT Music", duration: "04:19", seconds: 259 },
  { id: "top-3", title: "Resonance", artist: "HOME", source: "YT Music", duration: "03:32", seconds: 212 },
  { id: "top-4", title: "Nightcall", artist: "Kavinsky", source: "YT Music", duration: "04:18", seconds: 258 },
  { id: "top-5", title: "Instant Crush", artist: "Daft Punk", source: "YT Music", duration: "05:37", seconds: 337 },
  { id: "top-6", title: "Tech Noir", artist: "Gunship", source: "YT Music", duration: "04:57", seconds: 297 },
  { id: "top-7", title: "Running in the Night", artist: "FM-84", source: "YT Music", duration: "04:30", seconds: 270 },
  { id: "top-8", title: "Sunset", artist: "The Midnight", source: "YT Music", duration: "04:35", seconds: 275 },
  { id: "top-9", title: "A Real Hero", artist: "College & Electric Youth", source: "YT Music", duration: "04:27", seconds: 267 },
  { id: "top-10", title: "Veridis Quo", artist: "Daft Punk", source: "YT Music", duration: "05:45", seconds: 345 },
];

const EQ_BANDS = ["60Hz", "150Hz", "400Hz", "1kHz", "2.4kHz", "15kHz"];
const PRESET_VALUES = {
  Normal: [50, 50, 50, 50, 50, 50],
  Bassboost: [85, 78, 58, 48, 52, 55],
  Nightcore: [45, 52, 60, 70, 82, 86],
};

const SETUP_STEPS = [
  {
    id: "step-1",
    title: "1. Buat Bot & Salin Token di Discord Developer Portal",
    desc: "Klik link di bawah, pilih New Application, masuk ke tab Bot, lalu klik Reset Token dan salin token bot Anda.",
    actionType: "link",
    actionUrl: "https://discord.com/developers/applications",
    actionLabel: "discord.com/developers/applications",
  },
  {
    id: "step-2",
    title: "2. Aktifkan Privileged Gateway Intents",
    desc: "Di halaman Bot yang sama, aktifkan Message Content Intent dan Server Members Intent, lalu klik Save Changes.",
  },
  {
    id: "step-3",
    title: "3. Undang Bot ke Server Discord Anda",
    desc: "Buka OAuth2 -> URL Generator, centang scope bot dan applications.commands, pilih Connect, Speak, Send Messages, dan Embed Links.",
  },
  {
    id: "step-4",
    title: "4. Simpan Token & Target Channel di AetherBot",
    desc: "Masukkan Token Bot, nama Server, dan Voice Channel (misalnya #musik-chill) ke menu Bot Config.",
    actionType: "config",
    actionLabel: "Buka Bot Config",
  },
  {
    id: "step-5",
    title: "5. Masuk Voice Channel & Nyalakan Bot",
    desc: "Gabung ke Voice Channel di Discord, klik Start Bot di AetherBot, lalu cari lagu atau paste link YT Music.",
    actionType: "start",
    actionLabel: "Start Bot",
  },
];

function AetherLogo({ size = 32 }) {
  return (
    <svg
      className="brand-mark-svg"
      style={{ width: size, height: size }}
      viewBox="0 0 256 256"
      aria-hidden="true"
    >
      <path
        fill="#F5A623"
        fillRule="evenodd"
        d="M128 24 A104 104 0 1 0 128 232 A104 104 0 1 0 128 24 Z M106 83 L184 128 L106 173 Z M128 52 A76 76 0 0 1 200 104 L182 110 A58 58 0 0 0 128 70 Z M128 204 A76 76 0 0 1 56 152 L74 146 A58 58 0 0 0 128 186 Z"
      />
    </svg>
  );
}

function formatTime(sec) {
  const m = Math.floor(sec / 60);
  const s = Math.floor(sec % 60);
  return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
}

function extractYouTubeId(url) {
  if (!url) return null;
  const match = url.match(
    /(?:youtu\.be\/|youtube\.com\/(?:watch\?(?:.*&)?v=|embed\/|shorts\/)|music\.youtube\.com\/watch\?(?:.*&)?v=)([a-zA-Z0-9_-]{11})/
  );
  return match ? match[1] : null;
}

function getYouTubeThumb(url) {
  const id = extractYouTubeId(url);
  return id ? `https://i.ytimg.com/vi/${id}/hqdefault.jpg` : null;
}

const COVER_TONES = [
  "linear-gradient(135deg, #27211a 0%, #14141c 100%)",
  "linear-gradient(135deg, #1d222c 0%, #121218 100%)",
  "linear-gradient(135deg, #261e24 0%, #13131a 100%)",
  "linear-gradient(135deg, #1e2622 0%, #121218 100%)",
];

function TrackCover({ track, size = 44, className = "" }) {
  const [imgFailed, setImgFailed] = useState(false);
  const thumb = track?.thumb;
  const seed = String(track?.id || track?.title || "").split("").reduce((a, c) => a + c.charCodeAt(0), 0);
  const bg = COVER_TONES[seed % COVER_TONES.length];
  const initials = String(track?.title || "AB")
    .split(/\s+/)
    .slice(0, 2)
    .map((w) => w[0])
    .join("")
    .toUpperCase();

  if (thumb && !imgFailed) {
    return (
      <img
        src={thumb}
        alt={`Cover ${track.title}`}
        className={`track-thumb ${className}`}
        style={{ width: size, height: size }}
        loading="lazy"
        onError={() => setImgFailed(true)}
      />
    );
  }

  return (
    <span
      className={`track-thumb track-thumb-fallback ${className}`}
      style={{ width: size, height: size, background: bg }}
      aria-hidden="true"
    >
      <span className="track-thumb-label">{initials}</span>
    </span>
  );
}

export default function App() {
  const isTauri = typeof window !== "undefined" && "__TAURI_INTERNALS__" in window;

  const [botOnline, setBotOnline] = useState(false);
  const [activeTab, setActiveTab] = useState("home");
  const [nowPlayingExpanded, setNowPlayingExpanded] = useState(false);
  const [configOpen, setConfigOpen] = useState(false);

  const [guildName, setGuildName] = useState(() => localStorage.getItem("ab_guild") || "Komunitas Gaming");
  const [voiceChannel, setVoiceChannel] = useState(() => localStorage.getItem("ab_voice") || "#musik-chill");
  const [botToken, setBotToken] = useState(() => localStorage.getItem("ab_token") || "");

  const [linkInput, setLinkInput] = useState("");
  const [dropdownOpen, setDropdownOpen] = useState(false);
  const linkInputRef = useRef(null);
  const searchFormRef = useRef(null);
  const [statusMessage, setStatusMessage] = useState("");
  const [errorMessage, setErrorMessage] = useState("");

  const [currentTrack, setCurrentTrack] = useState({
    id: "np-0",
    title: "Midnight City",
    artist: "M83",
    source: "YT Music",
    requester: "@arib",
    duration: "03:54",
    seconds: 234,
  });
  const [isPlaying, setIsPlaying] = useState(false);
  const [progress, setProgress] = useState(102);
  const [volume, setVolume] = useState(75);
  const [loopMode, setLoopMode] = useState("queue");
  const [shuffle, setShuffle] = useState(false);

  const [queue, setQueue] = useState(YT_MUSIC_PICKS.slice(0, 3));
  const [playlists, setPlaylists] = useState(() => {
    try {
      const saved = JSON.parse(localStorage.getItem("ab_playlists_v1") || "null");
      if (Array.isArray(saved) && saved.length > 0) return saved;
    } catch {
      // ignore corrupted storage
    }
    return INITIAL_PLAYLISTS;
  });
  const [selectedPlaylistId, setSelectedPlaylistId] = useState(null);
  const [newPlaylistName, setNewPlaylistName] = useState("");
  const [playlistPickerTrack, setPlaylistPickerTrack] = useState(null);
  const coverInputRef = useRef(null);
  const audioInputRef = useRef(null);
  const [eqPreset, setEqPreset] = useState("Normal");
  const [eqBands, setEqBands] = useState(PRESET_VALUES.Normal);

  const allCatalog = [...YT_MUSIC_PICKS, ...YT_MUSIC_RECOMMENDATIONS];
  const trimmedQuery = linkInput.trim();
  const isUrlQuery = /^https?:\/\//i.test(trimmedQuery);
  const pastedThumb = isUrlQuery ? getYouTubeThumb(trimmedQuery) : null;

  const searchSuggestions = (() => {
    if (!trimmedQuery || isUrlQuery) return YT_MUSIC_RECOMMENDATIONS;
    const q = trimmedQuery.toLowerCase();
    const tokens = q.split(/\s+/).filter(Boolean);
    const scored = allCatalog
      .map((item) => {
        const hay = `${item.title} ${item.artist} ${item.reason || ""}`.toLowerCase();
        let score = 0;
        if (item.title.toLowerCase().startsWith(q)) score += 5;
        if (hay.includes(q)) score += 3;
        for (const t of tokens) {
          if (hay.includes(t)) score += 1;
        }
        return { item, score };
      })
      .sort((a, b) => b.score - a.score);
    const matched = scored.filter((s) => s.score > 0).map((s) => s.item);
    return matched.length > 0 ? matched.slice(0, 5) : YT_MUSIC_RECOMMENDATIONS.slice(0, 4);
  })();

  useEffect(() => {
    if (isTauri) {
      invoke("get_bot_status")
        .then((status) => setBotOnline(Boolean(status?.online)))
        .catch(() => {});
    }
  }, [isTauri]);

  useEffect(() => {
    if (!isPlaying) return;
    const timer = setInterval(() => {
      setProgress((prev) => (prev + 1 >= currentTrack.seconds ? 0 : prev + 1));
    }, 1000);
    return () => clearInterval(timer);
  }, [isPlaying, currentTrack.seconds]);

  useEffect(() => {
    const onKeyDown = (e) => {
      if (e.key === "Escape") {
        if (playlistPickerTrack) setPlaylistPickerTrack(null);
        else if (configOpen) setConfigOpen(false);
        else if (dropdownOpen) setDropdownOpen(false);
        else if (nowPlayingExpanded) setNowPlayingExpanded(false);
      }
    };
    const onPointerDown = (e) => {
      if (searchFormRef.current && !searchFormRef.current.contains(e.target)) {
        setDropdownOpen(false);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    window.addEventListener("pointerdown", onPointerDown);
    return () => {
      window.removeEventListener("keydown", onKeyDown);
      window.removeEventListener("pointerdown", onPointerDown);
    };
  }, [playlistPickerTrack, configOpen, dropdownOpen, nowPlayingExpanded]);

  const toggleBotEngine = async () => {
    const nextOnline = !botOnline;
    if (isTauri) {
      try {
        if (nextOnline) {
          await invoke("start_bot", { token: botToken, guildName, voiceChannel });
        } else {
          await invoke("stop_bot");
        }
      } catch (err) {
        setErrorMessage(String(err));
        return;
      }
    }
    setBotOnline(nextOnline);
    if (!nextOnline) setIsPlaying(false);
    setStatusMessage(nextOnline ? "Bot dinyalakan (Online)." : "Bot dimatikan (Offline).");
  };

  const cycleLoop = () => {
    setLoopMode((m) => (m === "off" ? "song" : m === "song" ? "queue" : "off"));
  };

  const playTrackNow = (track, expandPlayer = true) => {
    if (isTauri && !botOnline) {
      setErrorMessage("Bot sedang OFFLINE. Tekan Start Bot terlebih dulu untuk memutar ke Discord.");
      return;
    }
    setErrorMessage("");
    setCurrentTrack({ ...track, requester: "@arib" });
    setProgress(0);
    setIsPlaying(true);
    const isMobileView = typeof window !== "undefined" && window.innerWidth <= 820;
    if (expandPlayer && isMobileView) setNowPlayingExpanded(true);
  };

  const addToQueue = async (track, atFront = false) => {
    setErrorMessage("");
    if (isTauri && !atFront) {
      try {
        await invoke("enqueue_track", {
          track: {
            id: track.id,
            title: track.title,
            artist: track.artist,
            source: track.source,
            duration: track.duration,
          },
        });
      } catch (err) {
        setErrorMessage(String(err));
        return;
      }
    }
    const entry = { ...track, uid: `${track.id}-${Date.now()}-${Math.random().toString(36).slice(2, 6)}` };
    setQueue((prev) => (atFront ? [entry, ...prev] : [...prev, entry]));
    setStatusMessage(
      atFront
        ? `Didulukan ke urutan #1: ${track.title}`
        : `Ditambahkan ke antrean: ${track.title}`
    );
  };

  const removeQueueItem = (index) => {
    setQueue((prev) => {
      const removed = prev[index];
      if (removed) setStatusMessage(`Dihapus dari antrean: ${removed.title}`);
      return prev.filter((_, i) => i !== index);
    });
  };

  const moveQueueItem = (fromIndex, toIndex) => {
    setQueue((prev) => {
      if (toIndex < 0 || toIndex >= prev.length || fromIndex === toIndex) return prev;
      const next = [...prev];
      const [moved] = next.splice(fromIndex, 1);
      next.splice(toIndex, 0, moved);
      return next;
    });
  };

  const playQueueNext = (index) => {
    if (index <= 0) return;
    setQueue((prev) => {
      const item = prev[index];
      if (!item) return prev;
      const next = [...prev];
      next.splice(index, 1);
      next.unshift(item);
      setStatusMessage(`Didulukan ke urutan #1: ${item.title}`);
      return next;
    });
  };

  const playQueueItemNow = (item, index) => {
    if (isTauri && !botOnline) {
      setErrorMessage("Bot sedang OFFLINE. Tekan Start Bot terlebih dulu untuk memutar ke Discord.");
      return;
    }
    setQueue((prev) => prev.filter((_, i) => i !== index));
    playTrackNow(item, true);
  };

  const shuffleQueue = () => {
    if (queue.length < 2) return;
    setQueue((prev) => {
      const next = [...prev];
      for (let i = next.length - 1; i > 0; i--) {
        const j = Math.floor(Math.random() * (i + 1));
        [next[i], next[j]] = [next[j], next[i]];
      }
      return next;
    });
    setStatusMessage("Urutan antrean diacak.");
  };

  const clearQueue = () => {
    setQueue([]);
    setStatusMessage("Semua antrean berhasil dihapus.");
  };

  const persistPlaylists = (next) => {
    setPlaylists(next);
    try {
      localStorage.setItem("ab_playlists_v1", JSON.stringify(next));
    } catch {
      setErrorMessage("Penyimpanan lokal penuh. Gunakan gambar cover berukuran lebih kecil.");
    }
  };

  const createPlaylist = (name, initialTrack = null) => {
    const clean = name.trim();
    if (!clean) {
      setErrorMessage("Nama playlist harus diisi dulu sebelum menekan Buat.");
      return;
    }
    setErrorMessage("");
    const newPl = {
      id: `pl-${Date.now()}`,
      name: clean,
      cover: null,
      tracks: initialTrack ? [{ ...initialTrack, uid: `${initialTrack.id}-${Date.now()}` }] : [],
    };
    const next = [newPl, ...playlists];
    persistPlaylists(next);
    setNewPlaylistName("");
    if (initialTrack) {
      setPlaylistPickerTrack(null);
      setStatusMessage(`Playlist "${clean}" dibuat & "${initialTrack.title}" ditambahkan.`);
    } else {
      setStatusMessage(`Playlist "${clean}" dibuat.`);
    }
  };

  const deletePlaylist = (playlistId) => {
    const target = playlists.find((p) => p.id === playlistId);
    const next = playlists.filter((p) => p.id !== playlistId);
    persistPlaylists(next);
    if (selectedPlaylistId === playlistId) setSelectedPlaylistId(null);
    if (target) setStatusMessage(`Playlist "${target.name}" dihapus.`);
  };

  const addTrackToPlaylist = (playlistId, track) => {
    if (!track) return;
    const target = playlists.find((p) => p.id === playlistId);
    if (!target) return;
    const next = playlists.map((p) => {
      if (p.id !== playlistId) return p;
      return {
        ...p,
        tracks: [...(p.tracks || []), { ...track, uid: `${track.id}-${Date.now()}` }],
      };
    });
    persistPlaylists(next);
    setPlaylistPickerTrack(null);
    setStatusMessage(`"${track.title}" ditambahkan ke "${target.name}".`);
  };

  const removeTrackFromPlaylist = (playlistId, trackIndex) => {
    const next = playlists.map((p) => {
      if (p.id !== playlistId) return p;
      return {
        ...p,
        tracks: (p.tracks || []).filter((_, i) => i !== trackIndex),
      };
    });
    persistPlaylists(next);
  };

  const handlePlaylistCoverChange = (playlistId, file) => {
    if (!file) return;
    if (!file.type.startsWith("image/")) {
      setErrorMessage("Pilih file gambar (JPG, PNG, WebP) untuk foto playlist.");
      return;
    }
    const reader = new FileReader();
    reader.onload = () => {
      const dataUrl = String(reader.result || "");
      const next = playlists.map((p) => (p.id === playlistId ? { ...p, cover: dataUrl } : p));
      persistPlaylists(next);
      setStatusMessage("Foto cover playlist diperbarui.");
    };
    reader.readAsDataURL(file);
  };

  const handleUploadAudioFiles = (playlistId, fileList) => {
    const files = Array.from(fileList || []);
    if (files.length === 0) return;

    const newTracks = files.map((file, i) => ({
      id: `local-${Date.now()}-${i}`,
      title: file.name.replace(/\.[^/.]+$/, ""),
      artist: "File Lokal",
      source: "Local File",
      duration: "LOCAL",
      seconds: 210,
      audioUrl: URL.createObjectURL(file),
      uid: `local-${Date.now()}-${i}-${Math.random().toString(36).slice(2, 5)}`,
    }));

    const next = playlists.map((p) => {
      if (p.id !== playlistId) return p;
      return { ...p, tracks: [...(p.tracks || []), ...newTracks] };
    });
    persistPlaylists(next);
    setStatusMessage(`${newTracks.length} file audio ditambahkan ke playlist.`);

    newTracks.forEach((tr) => {
      const probe = new Audio();
      probe.preload = "metadata";
      probe.src = tr.audioUrl;
      probe.onloadedmetadata = () => {
        if (Number.isFinite(probe.duration) && probe.duration > 0) {
          const durSec = Math.round(probe.duration);
          const durText = formatTime(durSec);
          setPlaylists((curr) =>
            curr.map((p) =>
              p.id !== playlistId
                ? p
                : {
                    ...p,
                    tracks: (p.tracks || []).map((t) =>
                      t.uid === tr.uid ? { ...t, duration: durText, seconds: durSec } : t
                    ),
                  }
            )
          );
        }
      };
    });
  };

  const handleSkip = () => {
    if (queue.length === 0) {
      setStatusMessage("Antrean kosong. Tambahkan lagu dari Quick Picks atau pencarian.");
      return;
    }
    const [next, ...rest] = queue;
    setQueue(rest);
    playTrackNow(next, false);
  };

  const handleLinkSubmit = (e) => {
    e.preventDefault();
    const raw = linkInput.trim();
    if (!raw) {
      setErrorMessage("Masukkan link YouTube / YT Music / Spotify atau judul lagu.");
      return;
    }
    const isUrl = /^https?:\/\//i.test(raw);
    const source = raw.includes("music.youtube")
      ? "YT Music"
      : raw.includes("spotify")
      ? "Spotify"
      : isUrl
      ? "YouTube URL"
      : "YT Music Search";

    playTrackNow(
      {
        id: `link-${Date.now()}`,
        title: isUrl ? `Stream (${source})` : raw,
        artist: isUrl ? raw.slice(0, 34) : "Direct Request",
        source,
        duration: "03:45",
        seconds: 225,
        thumb: isUrl ? getYouTubeThumb(raw) : null,
      },
      true
    );
    setLinkInput("");
    setDropdownOpen(false);
    setStatusMessage(`Memutar dari ${source}`);
  };

  const handlePresetChange = (name) => {
    setEqPreset(name);
    setEqBands(PRESET_VALUES[name]);
  };

  const saveBotConfig = (e) => {
    e.preventDefault();
    localStorage.setItem("ab_guild", guildName);
    localStorage.setItem("ab_voice", voiceChannel);
    localStorage.setItem("ab_token", botToken);
    setConfigOpen(false);
    setStatusMessage("Konfigurasi bot disimpan lokal di perangkat.");
  };

  const renderNowPlayingContent = (isOverlay = false) => (
    <>
      <div className="np-header">
        <button
          type="button"
          className="icon-btn-44"
          aria-label="Perkecil ke Mini Player"
          onClick={() => setNowPlayingExpanded(false)}
        >
          <ChevronDown size={22} />
        </button>
        <span className="np-header-title">Now Playing</span>
        <button
          type="button"
          className="icon-btn-44"
          aria-label="Pengaturan Bot"
          onClick={() => setConfigOpen(true)}
        >
          <Shield size={18} />
        </button>
      </div>

      <div className={`np-art-stage ${isPlaying ? "is-playing" : ""}`}>
        {currentTrack.thumb ? (
          <TrackCover track={currentTrack} size={220} className="np-cover-img" />
        ) : (
          <div
            className={`vinyl-disc ${isPlaying ? "spinning" : ""}`}
            style={{ width: 176, height: 176 }}
          >
            <div className="vinyl-spindle" style={{ width: 14, height: 14 }} />
          </div>
        )}
      </div>

      <div className="np-meta" key={currentTrack.id}>
        <h2>{currentTrack.title}</h2>
        <p>
          {currentTrack.artist} | {currentTrack.source} | {currentTrack.requester || "@arib"}
        </p>
      </div>

      <div className="seek-wrap">
        <input
          type="range"
          min={0}
          max={currentTrack.seconds}
          value={progress}
          aria-label="Posisi lagu"
          onChange={(e) => setProgress(Number(e.target.value))}
        />
        <div className="time-row">
          <span>{formatTime(progress)}</span>
          <span>{currentTrack.duration}</span>
        </div>
      </div>

      <div className="transport-row">
        <button
          type="button"
          className="icon-btn-44"
          aria-label={`Shuffle ${shuffle ? "aktif" : "mati"}`}
          onClick={() => setShuffle((s) => !s)}
          style={{ color: shuffle ? "var(--accent)" : "var(--text-secondary)" }}
        >
          <Shuffle size={18} />
        </button>
        <button
          type="button"
          className="icon-btn-44"
          aria-label="Ulang lagu"
          onClick={() => setProgress(0)}
        >
          <ChevronLeft size={24} />
        </button>
        <button
          type="button"
          className="orb-play"
          aria-label={isPlaying ? "Pause lagu" : "Putar lagu"}
          onClick={() => setIsPlaying((p) => !p)}
        >
          {isPlaying ? <Pause size={24} /> : <Play size={24} style={{ marginLeft: 2 }} />}
        </button>
        <button
          type="button"
          className="icon-btn-44"
          aria-label="Lagu berikutnya"
          onClick={handleSkip}
        >
          <ChevronRight size={24} />
        </button>
        <button
          type="button"
          className="icon-btn-44"
          aria-label={`Loop mode: ${loopMode}`}
          onClick={cycleLoop}
          style={{ color: loopMode !== "off" ? "var(--accent)" : "var(--text-secondary)" }}
        >
          <Repeat size={18} />
        </button>
      </div>

      <div className="glass-util-pill">
        <button
          type="button"
          className="icon-btn-44"
          aria-label="Buka Antrean"
          onClick={() => {
            setActiveTab("queue");
            if (isOverlay) setNowPlayingExpanded(false);
          }}
        >
          <BarChart2 size={18} />
        </button>
        <button
          type="button"
          className="icon-btn-44"
          aria-label="Buka Equalizer"
          onClick={() => {
            setActiveTab("equalizer");
            if (isOverlay) setNowPlayingExpanded(false);
          }}
        >
          <Activity size={18} />
        </button>
        <button
          type="button"
          className="icon-btn-44"
          aria-label="Buka Playlists"
          onClick={() => {
            setActiveTab("playlists");
            if (isOverlay) setNowPlayingExpanded(false);
          }}
        >
          <Folder size={18} />
        </button>
        <button
          type="button"
          className="icon-btn-44"
          aria-label="Buka Konfigurasi Bot"
          onClick={() => setConfigOpen(true)}
        >
          <Shield size={18} />
        </button>
      </div>

      <div className="vol-row">
        <Volume2 size={17} color="#92929f" />
        <input
          type="range"
          min={0}
          max={100}
          value={volume}
          aria-label="Volume"
          onChange={(e) => setVolume(Number(e.target.value))}
        />
        <span className="mono" style={{ fontSize: 11, color: "var(--text-secondary)", minWidth: 32 }}>
          {volume}%
        </span>
      </div>
    </>
  );

  return (
    <div className="app-shell">
      {/* PC Sidebar */}
      <aside className="sidebar" aria-label="Navigasi utama">
        <div className="sidebar-top">
          <div className="brand-row">
            <AetherLogo size={32} />
            <div>
              <h1 className="brand-title">AetherBot</h1>
              <p className="brand-sub">RUST AUDIO CORE</p>
            </div>
          </div>

          <nav className="sidebar-nav">
            <button
              type="button"
              className={`nav-item ${activeTab === "home" ? "active" : ""}`}
              onClick={() => setActiveTab("home")}
            >
              <span className="nav-item-left">
                <Home size={16} />
                <span>Home & YT Music</span>
              </span>
            </button>
            <button
              type="button"
              className={`nav-item ${activeTab === "search" ? "active" : ""}`}
              onClick={() => setActiveTab("search")}
            >
              <span className="nav-item-left">
                <Search size={16} />
                <span>Search</span>
              </span>
            </button>
            <button
              type="button"
              className={`nav-item ${activeTab === "queue" ? "active" : ""}`}
              onClick={() => setActiveTab("queue")}
            >
              <span className="nav-item-left">
                <BarChart2 size={16} />
                <span>Queue</span>
              </span>
              <span className="nav-count">{String(queue.length).padStart(2, "0")}</span>
            </button>
            <button
              type="button"
              className={`nav-item ${activeTab === "playlists" ? "active" : ""}`}
              onClick={() => setActiveTab("playlists")}
            >
              <span className="nav-item-left">
                <Folder size={16} />
                <span>Playlists</span>
              </span>
            </button>
            <button
              type="button"
              className={`nav-item ${activeTab === "equalizer" ? "active" : ""}`}
              onClick={() => setActiveTab("equalizer")}
            >
              <span className="nav-item-left">
                <Activity size={16} />
                <span>Equalizer</span>
              </span>
            </button>
            <button
              type="button"
              className={`nav-item ${activeTab === "guide" ? "active" : ""}`}
              onClick={() => setActiveTab("guide")}
            >
              <span className="nav-item-left">
                <BookOpen size={16} />
                <span>Setup Guide</span>
              </span>
            </button>
          </nav>
        </div>

        <div className="engine-block">
          <div className="engine-line">
            <span className="engine-title">
              <span className={`status-dot ${botOnline ? "online" : ""}`} />
              <span>Bot Engine</span>
            </span>
            <span className={`engine-badge ${botOnline ? "online" : ""}`}>
              {botOnline ? "ONLINE" : "OFFLINE"}
            </span>
          </div>
          <p className="engine-meta">{voiceChannel} | {guildName}</p>
          <button
            type="button"
            className={`btn-power ${botOnline ? "online" : "offline"}`}
            onClick={toggleBotEngine}
          >
            <Power size={15} />
            <span>{botOnline ? "Stop Bot" : "Start Bot"}</span>
          </button>
        </div>
      </aside>

      {/* Main Column */}
      <main className="main-col">
        {/* Mobile Header */}
        <header className="mobile-only-header">
          <div className="brand-row" style={{ padding: 0 }}>
            <AetherLogo size={28} />
            <span style={{ fontSize: 16, fontWeight: 700, letterSpacing: "-0.02em" }}>
              AetherBot
            </span>
          </div>
          <div className="mobile-header-actions">
            <button
              type="button"
              className={`mobile-head-icon ${activeTab === "equalizer" ? "active" : ""}`}
              aria-label="Equalizer"
              onClick={() => setActiveTab("equalizer")}
            >
              <Activity size={17} />
            </button>
            <button
              type="button"
              className={`mobile-head-icon ${activeTab === "guide" ? "active" : ""}`}
              aria-label="Setup Guide"
              onClick={() => setActiveTab("guide")}
            >
              <BookOpen size={17} />
            </button>
            <button
              type="button"
              className={`mobile-bot-pill ${botOnline ? "online" : ""}`}
              onClick={toggleBotEngine}
            >
              <span className={`status-dot ${botOnline ? "online" : ""}`} />
              <span>{botOnline ? "ONLINE" : "OFFLINE"}</span>
            </button>
          </div>
        </header>

        {/* Top Command / Search Bar */}
        <div className="topbar">
          <form className="link-form" ref={searchFormRef} onSubmit={handleLinkSubmit}>
            <div className="link-input-wrap">
              <Search size={15} color="#92929f" />
              <input
                ref={linkInputRef}
                type="text"
                value={linkInput}
                onFocus={() => {
                  setActiveTab("search");
                  if (trimmedQuery && !isUrlQuery) setDropdownOpen(true);
                }}
                onChange={(e) => {
                  const val = e.target.value;
                  setLinkInput(val);
                  if (activeTab !== "search") setActiveTab("search");
                  setDropdownOpen(Boolean(val.trim()) && !/^https?:\/\//i.test(val.trim()));
                }}
                placeholder="Search songs or paste YouTube / YT Music link..."
                aria-label="Paste link atau cari lagu"
              />
              {linkInput && (
                <button
                  type="button"
                  aria-label="Bersihkan pencarian"
                  onClick={() => {
                    setLinkInput("");
                    setDropdownOpen(false);
                    linkInputRef.current?.focus();
                  }}
                  style={{ color: "#92929f", display: "grid", placeItems: "center" }}
                >
                  <X size={15} />
                </button>
              )}
            </div>
            <button type="submit" className="btn-play-link">
              Play
            </button>

            {dropdownOpen && trimmedQuery && !isUrlQuery && (
              <div className="search-glass-dropdown" role="listbox" aria-label="Hasil terdekat YT Music">
                <p className="eyebrow" style={{ padding: "4px 10px 6px" }}>
                  Closest Matches / YT Music
                </p>
                {searchSuggestions.map((track) => (
                  <div className="search-glass-row" key={track.id}>
                    <button
                      type="button"
                      className="track-row-main"
                      onClick={() => {
                        setDropdownOpen(false);
                        setLinkInput("");
                        playTrackNow(track, true);
                      }}
                    >
                      <TrackCover track={track} size={40} />
                      <div className="track-info">
                        <p className="track-title" style={{ fontSize: 13 }}>{track.title}</p>
                        <p className="track-sub" style={{ fontSize: 11 }}>
                          {track.artist} | {track.reason || track.source}
                        </p>
                      </div>
                    </button>
                    <span className="track-dur">{track.duration}</span>
                    <div className="row-actions">
                      <button
                        type="button"
                        className="btn-row-icon"
                        title="Duluan / Putar berikutnya"
                        aria-label={`Duluan ${track.title} ke urutan #1`}
                        onClick={() => addToQueue(track, true)}
                      >
                        <ArrowUpToLine size={14} />
                      </button>
                      <button
                        type="button"
                        className="btn-row-icon"
                        title="Tambah ke akhir antrean"
                        aria-label={`Tambah ${track.title} ke antrean`}
                        onClick={() => addToQueue(track, false)}
                      >
                        <Plus size={15} />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </form>

          <div className="topbar-right">
            <span className="guild-label">{guildName}</span>
            <button
              type="button"
              className="config-link"
              onClick={() => setConfigOpen(true)}
            >
              Config
            </button>
          </div>
        </div>

        <section className="main-content">
          {errorMessage && (
            <div className="toast-banner error">
              <span>{errorMessage}</span>
              <button type="button" aria-label="Tutup error" onClick={() => setErrorMessage("")}>
                <X size={16} />
              </button>
            </div>
          )}

          {statusMessage && !errorMessage && (
            <div className="toast-banner">
              <span>{statusMessage}</span>
              <button type="button" aria-label="Tutup pesan" onClick={() => setStatusMessage("")}>
                <X size={16} />
              </button>
            </div>
          )}

          {/* PC Hero Stage */}
          <div className="hero-stage">
            <div className="vinyl-sleeve">
              {currentTrack.thumb ? (
                <TrackCover track={currentTrack} size={136} className="hero-cover-img" />
              ) : (
                <div
                  className={`vinyl-disc ${isPlaying ? "spinning" : ""}`}
                  style={{ width: 108, height: 108 }}
                >
                  <div className="vinyl-spindle" />
                </div>
              )}
            </div>
            <div className="hero-info">
              <p className="eyebrow">
                {isPlaying ? "NOW PLAYING" : "NOW PLAYING / STANDBY"}
              </p>
              <h2 className="hero-title">{currentTrack.title}</h2>
              <p className="hero-artist">
                {currentTrack.artist} | {currentTrack.source} | {currentTrack.requester || "@arib"}
              </p>
              <div className="hero-seek-wrap">
                <input
                  type="range"
                  min={0}
                  max={currentTrack.seconds}
                  value={progress}
                  aria-label="Posisi putar"
                  onChange={(e) => setProgress(Number(e.target.value))}
                />
                <div className="time-row">
                  <span>{formatTime(progress)}</span>
                  <span>{currentTrack.duration}</span>
                </div>
              </div>
              <div className="hero-controls">
                <button
                  type="button"
                  className="btn-hero-play"
                  onClick={() => setIsPlaying((p) => !p)}
                >
                  {isPlaying ? <Pause size={15} /> : <Play size={15} />}
                  <span>{isPlaying ? "Pause" : "Play"}</span>
                </button>
                <button type="button" className="text-action" onClick={handleSkip}>
                  Skip Next
                </button>
                <button
                  type="button"
                  className={`text-action ${loopMode !== "off" ? "active" : ""}`}
                  onClick={cycleLoop}
                >
                  Loop: {loopMode}
                </button>
                <span className="mono" style={{ marginLeft: "auto", fontSize: 11, color: "var(--text-muted)" }}>
                  VOL {volume}%
                </span>
              </div>
            </div>
          </div>

          {activeTab === "search" && (
            <div className="view-animate">
              <div className="section-header" style={{ marginBottom: 14 }}>
                <div>
                  <h2 className="section-title">
                    {isUrlQuery ? "Direct Link Detected" : "Explore & YT Music"}
                  </h2>
                  <p className="section-sub">
                    {isUrlQuery
                      ? "Tekan tombol Play di atas untuk langsung memutar link ini."
                      : "Ketik di bar atas untuk melihat hasil terdekat, atau jelajahi mix & top chart di bawah."}
                  </p>
                </div>
              </div>

              {isUrlQuery && (
                <div className="link-preview-card" style={{ marginBottom: 20 }}>
                  <TrackCover
                    track={{
                      id: trimmedQuery,
                      title: "YouTube",
                      thumb: pastedThumb,
                    }}
                    size={68}
                  />
                  <div className="track-info">
                    <p className="track-title">
                      {pastedThumb ? "Preview Thumbnail YouTube" : "Link Terdeteksi"}
                    </p>
                    <p className="track-sub">{trimmedQuery}</p>
                  </div>
                </div>
              )}

              <div className="search-sections">
                  <div>
                    <div className="section-header" style={{ marginBottom: 12 }}>
                      <h3 className="section-title">Mixes for You</h3>
                      <span className="mono" style={{ fontSize: 10.5, color: "var(--text-muted)" }}>
                        SAMPLE
                      </span>
                    </div>
                    <div className="mix-grid">
                      {SEARCH_MIXES.map((mix) => (
                        <button
                          key={mix.id}
                          type="button"
                          className="mix-card"
                          onClick={() => {
                            setQueue(YT_MUSIC_PICKS);
                            setActiveTab("queue");
                            setStatusMessage(`Mix "${mix.title}" dimuat ke antrean.`);
                          }}
                        >
                          <TrackCover track={{ id: mix.id, title: mix.title }} size={48} />
                          <div className="track-info">
                            <p className="track-title">{mix.title}</p>
                            <p className="track-sub">{mix.sub}</p>
                          </div>
                        </button>
                      ))}
                    </div>
                  </div>

                  <div>
                    <div className="section-header" style={{ marginBottom: 10 }}>
                      <h3 className="section-title">Sering Diputar</h3>
                    </div>
                    <div className="track-list">
                      {YT_MUSIC_RECOMMENDATIONS.map((track) => (
                        <div className="track-row" key={track.id}>
                          <button
                            type="button"
                            className="track-row-main"
                            onClick={() => playTrackNow(track, true)}
                          >
                            <TrackCover track={track} size={42} />
                            <div className="track-info">
                              <p className="track-title">{track.title}</p>
                              <p className="track-sub">{track.artist} | {track.reason}</p>
                            </div>
                          </button>
                          <span className="track-dur">{track.duration}</span>
                          <div className="row-actions">
                            <button
                              type="button"
                              className="btn-row-icon"
                              title="Duluan / Putar berikutnya"
                              aria-label={`Duluan ${track.title} ke urutan #1`}
                              onClick={() => addToQueue(track, true)}
                            >
                              <ArrowUpToLine size={15} />
                            </button>
                            <button
                              type="button"
                              className="btn-row-icon"
                              title="Tambah ke akhir antrean"
                              aria-label={`Tambah ${track.title} ke antrean`}
                              onClick={() => addToQueue(track, false)}
                            >
                              <Plus size={16} />
                            </button>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>

                  <div>
                    <div className="section-header" style={{ marginBottom: 10 }}>
                      <h3 className="section-title">Top 10 YT Music</h3>
                      <span className="mono" style={{ fontSize: 10.5, color: "var(--text-muted)" }}>
                        SAMPLE CHART
                      </span>
                    </div>
                    <div className="track-list">
                      {TOP_10_SAMPLE.map((track, idx) => (
                        <div className="track-row" key={track.id}>
                          <button
                            type="button"
                            className="track-row-main"
                            onClick={() => playTrackNow(track, true)}
                          >
                            <span className="track-index">{String(idx + 1).padStart(2, "0")}</span>
                            <TrackCover track={track} size={40} />
                            <div className="track-info">
                              <p className="track-title">{track.title}</p>
                              <p className="track-sub">{track.artist}</p>
                            </div>
                          </button>
                          <span className="track-dur">{track.duration}</span>
                          <div className="row-actions">
                            <button
                              type="button"
                              className="btn-row-icon"
                              title="Duluan / Putar berikutnya"
                              aria-label={`Duluan ${track.title} ke urutan #1`}
                              onClick={() => addToQueue(track, true)}
                            >
                              <ArrowUpToLine size={15} />
                            </button>
                            <button
                              type="button"
                              className="btn-row-icon"
                              title="Tambah ke akhir antrean"
                              aria-label={`Tambah ${track.title} ke antrean`}
                              onClick={() => addToQueue(track, false)}
                            >
                              <Plus size={16} />
                            </button>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
            </div>
          )}

          {activeTab === "home" && (
            <div className="view-animate">
              <div className="section-header" style={{ marginBottom: 14 }}>
                <h2 className="section-title">Quick Picks</h2>
              </div>
              <div className="list-col-head">
                <span>TRACK / ARTIST</span>
                <span>DURATION</span>
              </div>
              <div className="track-list">
                {YT_MUSIC_PICKS.map((track) => {
                  const isCurrent = currentTrack.id === track.id;
                  return (
                    <div className={`track-row ${isCurrent ? "is-current" : ""}`} key={track.id}>
                      <button
                        type="button"
                        className="track-row-main"
                        onClick={() => playTrackNow(track, true)}
                      >
                        <div className="cover-wrap">
                          <TrackCover track={track} size={44} />
                        </div>
                        <div className="track-info">
                          <p className="track-title">
                            {track.title}
                            {isCurrent && (
                              <span className={`eq-bars inline-eq ${isPlaying ? "playing" : ""}`} aria-hidden="true">
                                <i />
                                <i />
                                <i />
                              </span>
                            )}
                          </p>
                          <p className="track-sub">
                            {track.artist} | {track.source}
                          </p>
                        </div>
                      </button>
                      <span className="track-dur">{track.duration}</span>
                      <div className="row-actions">
                        <button
                          type="button"
                          className="btn-row-icon"
                          title="Tambah ke Playlist"
                          aria-label={`Tambah ${track.title} ke playlist`}
                          onClick={() => setPlaylistPickerTrack(track)}
                        >
                          <FolderPlus size={15} />
                        </button>
                        <button
                          type="button"
                          className="btn-row-icon"
                          title="Duluan / Putar berikutnya"
                          aria-label={`Duluan ${track.title} ke urutan #1`}
                          onClick={() => addToQueue(track, true)}
                        >
                          <ArrowUpToLine size={15} />
                        </button>
                        <button
                          type="button"
                          className="btn-row-icon"
                          title="Tambah ke akhir antrean"
                          aria-label={`Tambah ${track.title} ke antrean`}
                          onClick={() => addToQueue(track, false)}
                        >
                          <Plus size={16} />
                        </button>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {activeTab === "queue" && (
            <div className="view-animate">
              <div className="section-header" style={{ marginBottom: 14 }}>
                <div>
                  <h2 className="section-title">Up Next Queue ({queue.length})</h2>
                  <p className="section-sub">Loop Mode: {loopMode}</p>
                </div>
                {queue.length > 0 && (
                  <div className="queue-header-actions">
                    {queue.length > 1 && (
                      <button
                        type="button"
                        className="queue-head-btn"
                        onClick={shuffleQueue}
                        aria-label="Acak urutan antrean"
                      >
                        <Shuffle size={14} />
                        <span>Shuffle</span>
                      </button>
                    )}
                    <button
                      type="button"
                      className="queue-head-btn danger"
                      onClick={clearQueue}
                      aria-label="Hapus semua antrean"
                    >
                      <Trash2 size={14} />
                      <span>Clear All</span>
                    </button>
                  </div>
                )}
              </div>
              {queue.length === 0 ? (
                <p style={{ color: "var(--text-secondary)", fontSize: 13 }}>
                  Antrean masih kosong. Tambahkan lagu dari Quick Picks atau kolom pencarian.
                </p>
              ) : (
                <div className="track-list">
                  {queue.map((item, idx) => (
                    <div className="track-row" key={item.uid || `${item.id}-${idx}`}>
                      <button
                        type="button"
                        className="track-row-main"
                        onClick={() => playQueueItemNow(item, idx)}
                        title="Putar lagu ini sekarang"
                      >
                        <TrackCover track={item} size={40} />
                        <div className="track-info">
                          <p className="track-title">
                            {item.title}
                            {idx === 0 && <span className="next-tag">NEXT</span>}
                          </p>
                          <p className="track-sub">#{idx + 1} | {item.artist} | {item.duration}</p>
                        </div>
                      </button>
                      <div className="row-actions">
                        <button
                          type="button"
                          className="btn-row-icon"
                          title="Duluan (pindah ke #1)"
                          aria-label={`Duluan ${item.title} ke urutan pertama`}
                          disabled={idx === 0}
                          onClick={() => playQueueNext(idx)}
                        >
                          <ArrowUpToLine size={15} />
                        </button>
                        <button
                          type="button"
                          className="btn-row-icon"
                          title="Naikkan urutan"
                          aria-label={`Naikkan ${item.title}`}
                          disabled={idx === 0}
                          onClick={() => moveQueueItem(idx, idx - 1)}
                        >
                          <ChevronUp size={16} />
                        </button>
                        <button
                          type="button"
                          className="btn-row-icon"
                          title="Turunkan urutan"
                          aria-label={`Turunkan ${item.title}`}
                          disabled={idx === queue.length - 1}
                          onClick={() => moveQueueItem(idx, idx + 1)}
                        >
                          <ChevronDown size={16} />
                        </button>
                        <button
                          type="button"
                          className="btn-row-icon danger"
                          title="Hapus dari antrean"
                          aria-label={`Hapus ${item.title}`}
                          onClick={() => removeQueueItem(idx)}
                        >
                          <Trash2 size={15} />
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {activeTab === "playlists" && (() => {
            const activePl = playlists.find((p) => p.id === selectedPlaylistId) || null;
            if (activePl) {
              const plTracks = activePl.tracks || [];
              return (
                <div className="view-animate">
                  <button
                    type="button"
                    className="back-link-btn"
                    onClick={() => setSelectedPlaylistId(null)}
                  >
                    <ArrowLeft size={15} />
                    <span>Kembali ke Playlists</span>
                  </button>

                  <div className="pl-detail-head">
                    <button
                      type="button"
                      className="pl-cover-edit"
                      onClick={() => coverInputRef.current?.click()}
                      aria-label="Ubah foto cover playlist"
                      title="Klik untuk ganti foto playlist"
                    >
                      <TrackCover
                        track={{ id: activePl.id, title: activePl.name, thumb: activePl.cover }}
                        size={84}
                      />
                      <span className="pl-cover-badge">
                        <ImagePlus size={14} />
                      </span>
                    </button>
                    <input
                      ref={coverInputRef}
                      type="file"
                      accept="image/*"
                      hidden
                      onChange={(e) => {
                        handlePlaylistCoverChange(activePl.id, e.target.files?.[0]);
                        e.target.value = "";
                      }}
                    />

                    <div className="pl-detail-meta">
                      <p className="eyebrow">PLAYLIST</p>
                      <h2 className="section-title" style={{ fontSize: 22 }}>{activePl.name}</h2>
                      <p className="section-sub">{plTracks.length} lagu</p>
                      <div className="pl-detail-actions">
                        <button
                          type="button"
                          className="queue-head-btn primary"
                          onClick={() => {
                            if (plTracks.length === 0) {
                              setErrorMessage("Playlist masih kosong. Tambahkan lagu atau upload audio terlebih dulu.");
                              return;
                            }
                            setErrorMessage("");
                            setQueue(plTracks);
                            setActiveTab("queue");
                            setStatusMessage(`Playlist "${activePl.name}" dimuat ke antrean.`);
                          }}
                        >
                          <Play size={13} />
                          <span>Play All</span>
                        </button>
                        <button
                          type="button"
                          className="queue-head-btn"
                          onClick={() => audioInputRef.current?.click()}
                        >
                          <Upload size={13} />
                          <span>Upload Audio</span>
                        </button>
                        <button
                          type="button"
                          className="queue-head-btn danger"
                          aria-label={`Hapus playlist ${activePl.name}`}
                          onClick={() => deletePlaylist(activePl.id)}
                        >
                          <Trash2 size={13} />
                        </button>
                      </div>
                      <input
                        ref={audioInputRef}
                        type="file"
                        accept="audio/*,.mp3,.wav,.flac,.m4a,.ogg"
                        multiple
                        hidden
                        onChange={(e) => {
                          handleUploadAudioFiles(activePl.id, e.target.files);
                          e.target.value = "";
                        }}
                      />
                    </div>
                  </div>

                  {plTracks.length === 0 ? (
                    <p style={{ color: "var(--text-secondary)", fontSize: 13 }}>
                      Playlist kosong. Klik tombol <strong>+ Playlist</strong> di lagu mana saja atau tekan <strong>Upload Audio</strong> untuk menambah file musik dari perangkat Anda.
                    </p>
                  ) : (
                    <div className="track-list">
                      {plTracks.map((tr, idx) => (
                        <div className="track-row" key={tr.uid || `${tr.id}-${idx}`}>
                          <button
                            type="button"
                            className="track-row-main"
                            onClick={() => playTrackNow(tr, true)}
                          >
                            <TrackCover track={tr} size={42} />
                            <div className="track-info">
                              <p className="track-title">{tr.title}</p>
                              <p className="track-sub">{tr.artist} | {tr.source}</p>
                            </div>
                          </button>
                          <span className="track-dur">{tr.duration}</span>
                          <div className="row-actions">
                            <button
                              type="button"
                              className="btn-row-icon"
                              title="Duluan / Putar berikutnya"
                              aria-label={`Duluan ${tr.title}`}
                              onClick={() => addToQueue(tr, true)}
                            >
                              <ArrowUpToLine size={15} />
                            </button>
                            <button
                              type="button"
                              className="btn-row-icon"
                              title="Tambah ke antrean"
                              aria-label={`Tambah ${tr.title} ke antrean`}
                              onClick={() => addToQueue(tr, false)}
                            >
                              <Plus size={16} />
                            </button>
                            <button
                              type="button"
                              className="btn-row-icon danger"
                              title="Hapus dari playlist"
                              aria-label={`Hapus ${tr.title} dari playlist`}
                              onClick={() => removeTrackFromPlaylist(activePl.id, idx)}
                            >
                              <Trash2 size={15} />
                            </button>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              );
            }

            return (
              <div className="view-animate">
                <div className="section-header" style={{ marginBottom: 14 }}>
                  <div>
                    <h2 className="section-title">Saved Playlists ({playlists.length})</h2>
                    <p className="section-sub">Klik playlist untuk ganti foto, upload file audio, atau atur lagu.</p>
                  </div>
                </div>

                <form
                  className="create-pl-row"
                  onSubmit={(e) => {
                    e.preventDefault();
                    createPlaylist(newPlaylistName);
                  }}
                >
                  <input
                    type="text"
                    value={newPlaylistName}
                    onChange={(e) => setNewPlaylistName(e.target.value)}
                    placeholder="Buat playlist baru..."
                    aria-label="Nama playlist baru"
                  />
                  <button type="submit" className="queue-head-btn primary">
                    <Plus size={14} />
                    <span>Buat</span>
                  </button>
                </form>

                <div className="track-list">
                  {playlists.map((pl) => {
                    const count = (pl.tracks || []).length;
                    return (
                      <div className="track-row" key={pl.id}>
                        <button
                          type="button"
                          className="track-row-main"
                          onClick={() => setSelectedPlaylistId(pl.id)}
                        >
                          <TrackCover
                            track={{ id: pl.id, title: pl.name, thumb: pl.cover }}
                            size={46}
                          />
                          <div className="track-info">
                            <p className="track-title">{pl.name}</p>
                            <p className="track-sub">{count} lagu</p>
                          </div>
                        </button>
                        <div className="row-actions">
                          <button
                            type="button"
                            className="btn-row-icon"
                            title="Muat ke antrean"
                            aria-label={`Muat ${pl.name}`}
                            onClick={() => {
                              if (count === 0) {
                                setSelectedPlaylistId(pl.id);
                                return;
                              }
                              setQueue(pl.tracks);
                              setActiveTab("queue");
                              setStatusMessage(`Playlist "${pl.name}" dimuat ke antrean.`);
                            }}
                          >
                            <Play size={16} />
                          </button>
                          <button
                            type="button"
                            className="btn-row-icon danger"
                            title="Hapus playlist"
                            aria-label={`Hapus playlist ${pl.name}`}
                            onClick={() => deletePlaylist(pl.id)}
                          >
                            <Trash2 size={15} />
                          </button>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            );
          })()}

          {activeTab === "equalizer" && (
            <div className="console-panel view-animate">
              <p className="eyebrow">DSP EQUALIZER</p>
              <div className="preset-tabs">
                {Object.keys(PRESET_VALUES).map((preset) => (
                  <button
                    key={preset}
                    type="button"
                    className={`preset-tab ${eqPreset === preset ? "active" : ""}`}
                    onClick={() => handlePresetChange(preset)}
                  >
                    {preset}
                  </button>
                ))}
              </div>
              <div className="eq-bands">
                {EQ_BANDS.map((hz, i) => (
                  <div className="eq-band" key={hz}>
                    <input
                      type="range"
                      min={0}
                      max={100}
                      value={eqBands[i]}
                      aria-label={`Equalizer ${hz}`}
                      onChange={(e) => {
                        const next = [...eqBands];
                        next[i] = Number(e.target.value);
                        setEqBands(next);
                      }}
                    />
                    <span>{hz}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {activeTab === "guide" && (
            <div className="view-animate">
              <div className="section-header" style={{ marginBottom: 8 }}>
                <div>
                  <h2 className="section-title">Setup Guide</h2>
                  <p className="section-sub">
                    Panduan singkat menyiapkan dan menjalankan bot Discord di AetherBot.
                  </p>
                </div>
              </div>
              <div className="guide-list">
                {SETUP_STEPS.map((step, index) => (
                  <div className="guide-row" key={step.id}>
                    <span className="guide-check" aria-hidden="true">
                      {String(index + 1).padStart(2, "0")}
                    </span>
                    <div className="guide-body">
                      <h3>{step.title}</h3>
                      <p>{step.desc}</p>
                      {step.actionType === "link" && (
                        <a
                          href={step.actionUrl}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="guide-action"
                          style={{ display: "inline-flex", alignItems: "center", gap: 6, textDecoration: "none" }}
                        >
                          <span>{step.actionLabel}</span>
                          <ExternalLink size={13} />
                        </a>
                      )}
                      {step.actionType === "config" && (
                        <button
                          type="button"
                          className="guide-action"
                          onClick={() => setConfigOpen(true)}
                        >
                          {step.actionLabel}
                        </button>
                      )}
                      {step.actionType === "start" && (
                        <button
                          type="button"
                          className="guide-action"
                          onClick={async () => {
                            if (!botOnline) await toggleBotEngine();
                            setActiveTab("home");
                          }}
                        >
                          {step.actionLabel}
                        </button>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </section>

        {/* Liquid Glass Mini-Player Bar */}
        <div className="mini-player-dock" role="region" aria-label="Mini Player">
          <button
            type="button"
            className="mini-expand-btn"
            onClick={() => setNowPlayingExpanded(true)}
            aria-label="Buka layar penuh Now Playing"
          >
            {currentTrack.thumb ? (
              <TrackCover track={currentTrack} size={40} />
            ) : (
              <div
                className={`vinyl-disc ${isPlaying ? "spinning" : ""}`}
                style={{ width: 40, height: 40, flexShrink: 0 }}
              >
                <div className="vinyl-spindle" style={{ width: 6, height: 6 }} />
              </div>
            )}
            <div className="track-info">
              <p className="track-title">{currentTrack.title}</p>
              <p className="track-sub mono" style={{ fontSize: 11 }}>
                {currentTrack.artist} | {formatTime(progress)} / {currentTrack.duration}
              </p>
            </div>
          </button>
          <button
            type="button"
            className="mini-pause-btn"
            aria-label={isPlaying ? "Pause" : "Play"}
            onClick={() => setIsPlaying((p) => !p)}
          >
            {isPlaying ? <Pause size={16} /> : <Play size={16} style={{ marginLeft: 1 }} />}
          </button>
          <button
            type="button"
            className="btn-row-icon"
            aria-label="Lagu berikutnya"
            onClick={handleSkip}
          >
            <ChevronRight size={18} />
          </button>
        </div>
      </main>

      {/* Right Now Playing Panel (PC) */}
      <aside className="right-panel" aria-label="Now Playing Panel">
        <div className="np-glass-card">{renderNowPlayingContent(false)}</div>
      </aside>

      {/* Mobile Floating 5-Circle Liquid Glass Taskbar */}
      <nav className="mobile-floating-nav" aria-label="Navigasi bawah">
        <button
          type="button"
          className={`taskbar-circle ${activeTab === "home" && !configOpen ? "active" : ""}`}
          aria-label="Home"
          onClick={() => {
            setConfigOpen(false);
            setActiveTab("home");
          }}
        >
          <Home size={20} />
        </button>
        <button
          type="button"
          className={`taskbar-circle ${activeTab === "search" && !configOpen ? "active" : ""}`}
          aria-label="Search"
          onClick={() => {
            setConfigOpen(false);
            setActiveTab("search");
            window.scrollTo({ top: 0, behavior: "smooth" });
          }}
        >
          <Search size={18} />
        </button>
        <button
          type="button"
          className={`taskbar-circle ${activeTab === "queue" && !configOpen ? "active" : ""}`}
          aria-label="Queue"
          onClick={() => {
            setConfigOpen(false);
            setActiveTab("queue");
          }}
        >
          <BarChart2 size={18} />
        </button>
        <button
          type="button"
          className={`taskbar-circle ${activeTab === "playlists" && !configOpen ? "active" : ""}`}
          aria-label="Playlists"
          onClick={() => {
            setConfigOpen(false);
            setActiveTab("playlists");
          }}
        >
          <Folder size={18} />
        </button>
        <button
          type="button"
          className={`taskbar-circle ${configOpen ? "active" : ""}`}
          aria-label="Bot Config"
          onClick={() => setConfigOpen(true)}
        >
          <Shield size={18} />
        </button>
      </nav>

      {/* Mobile Smooth Slide-Up Now Playing Sheet (Spotify-style) */}
      <div
        className={`mobile-np-overlay ${nowPlayingExpanded ? "open" : ""}`}
        role="dialog"
        aria-modal={nowPlayingExpanded}
        aria-hidden={!nowPlayingExpanded}
        aria-label="Now Playing"
      >
        {renderNowPlayingContent(true)}
      </div>

      {/* Add to Playlist Modal */}
      {playlistPickerTrack && (
        <div
          className="modal-backdrop"
          role="dialog"
          aria-modal="true"
          aria-label="Tambah ke Playlist"
          onClick={(e) => {
            if (e.target === e.currentTarget) setPlaylistPickerTrack(null);
          }}
        >
          <div className="modal-card">
            <div className="section-header">
              <h2 className="section-title">Tambah ke Playlist</h2>
              <button
                type="button"
                className="icon-btn-44"
                aria-label="Tutup modal playlist"
                onClick={() => setPlaylistPickerTrack(null)}
              >
                <X size={18} />
              </button>
            </div>
            <div className="picker-track-preview">
              <TrackCover track={playlistPickerTrack} size={42} />
              <div className="track-info">
                <p className="track-title">{playlistPickerTrack.title}</p>
                <p className="track-sub">{playlistPickerTrack.artist}</p>
              </div>
            </div>
            <form
              className="create-pl-row"
              style={{ marginBottom: 4 }}
              onSubmit={(e) => {
                e.preventDefault();
                createPlaylist(newPlaylistName, playlistPickerTrack);
              }}
            >
              <input
                type="text"
                value={newPlaylistName}
                onChange={(e) => setNewPlaylistName(e.target.value)}
                placeholder="Buat playlist baru & masukkan..."
                aria-label="Buat playlist baru"
              />
              <button type="submit" className="queue-head-btn primary">
                <Plus size={14} />
              </button>
            </form>
            {errorMessage && (
              <p style={{ margin: 0, fontSize: 12, color: "var(--status-danger)" }}>
                {errorMessage}
              </p>
            )}
            <div className="picker-pl-list">
              {playlists.map((pl) => (
                <button
                  key={pl.id}
                  type="button"
                  className="track-row picker-pl-row"
                  onClick={() => addTrackToPlaylist(pl.id, playlistPickerTrack)}
                >
                  <TrackCover track={{ id: pl.id, title: pl.name, thumb: pl.cover }} size={38} />
                  <div className="track-info" style={{ textAlign: "left" }}>
                    <p className="track-title">{pl.name}</p>
                    <p className="track-sub">{(pl.tracks || []).length} lagu</p>
                  </div>
                  <Plus size={16} color="#92929f" />
                </button>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Bot Config Modal */}
      {configOpen && (
        <div
          className="modal-backdrop"
          role="dialog"
          aria-modal="true"
          aria-label="Bot Config"
          onClick={(e) => {
            if (e.target === e.currentTarget) setConfigOpen(false);
          }}
        >
          <form className="modal-card" onSubmit={saveBotConfig}>
            <div className="section-header">
              <h2 className="section-title">Bot Config (Lokal)</h2>
              <button
                type="button"
                className="icon-btn-44"
                aria-label="Tutup konfigurasi"
                onClick={() => setConfigOpen(false)}
              >
                <X size={18} />
              </button>
            </div>
            <div className="field-group">
              <label htmlFor="cfg-token">Discord Bot Token (disimpan lokal)</label>
              <input
                id="cfg-token"
                type="password"
                value={botToken}
                onChange={(e) => setBotToken(e.target.value)}
                placeholder="Paste token bot Discord Anda..."
              />
            </div>
            <div className="field-group">
              <label htmlFor="cfg-guild">Nama Server Discord</label>
              <input
                id="cfg-guild"
                type="text"
                value={guildName}
                onChange={(e) => setGuildName(e.target.value)}
              />
            </div>
            <div className="field-group">
              <label htmlFor="cfg-voice">Target Voice Channel</label>
              <input
                id="cfg-voice"
                type="text"
                value={voiceChannel}
                onChange={(e) => setVoiceChannel(e.target.value)}
              />
            </div>
            <button type="submit" className="btn-power offline" style={{ width: "100%" }}>
              Simpan Konfigurasi
            </button>
          </form>
        </div>
      )}
    </div>
  );
}
