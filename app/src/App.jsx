import React, { useEffect, useRef, useState } from "react";
import { invoke } from "@tauri-apps/api/core";
import {
  Activity,
  BarChart2,
  BookOpen,
  Check,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  Folder,
  Home,
  Pause,
  Play,
  Plus,
  Power,
  Repeat,
  Search,
  Shield,
  Shuffle,
  Trash2,
  Volume2,
  X,
} from "lucide-react";

const YT_MUSIC_PICKS = [
  {
    id: "ytm-1",
    title: "Resonance",
    artist: "HOME",
    source: "YT Music",
    duration: "03:32",
    seconds: 212,
    gradient: "linear-gradient(135deg, #8b5cf6, #4c1d95)",
  },
  {
    id: "ytm-2",
    title: "Nightcall",
    artist: "Kavinsky",
    source: "YT Music",
    duration: "04:18",
    seconds: 258,
    gradient: "linear-gradient(135deg, #f59e0b, #b45309)",
  },
  {
    id: "ytm-3",
    title: "After Dark",
    artist: "Mr.Kitty",
    source: "YT Music",
    duration: "04:19",
    seconds: 259,
    gradient: "linear-gradient(135deg, #ec4899, #7c3aed)",
  },
  {
    id: "ytm-4",
    title: "Instant Crush",
    artist: "Daft Punk",
    source: "YT Music",
    duration: "05:37",
    seconds: 337,
    gradient: "linear-gradient(135deg, #6366f1, #312e81)",
  },
];

const YT_MUSIC_RECOMMENDATIONS = [
  {
    id: "rec-1",
    title: "Tech Noir",
    artist: "Gunship",
    source: "YT Music",
    reason: "Mirip dengan Midnight City",
    duration: "04:57",
    seconds: 297,
    gradient: "linear-gradient(135deg, #7c3aed, #db2777)",
  },
  {
    id: "rec-2",
    title: "Running in the Night",
    artist: "FM-84",
    source: "YT Music",
    reason: "Satu genre Synthwave",
    duration: "04:30",
    seconds: 270,
    gradient: "linear-gradient(135deg, #f59e0b, #7c3aed)",
  },
  {
    id: "rec-3",
    title: "Sunset",
    artist: "The Midnight",
    source: "YT Music",
    reason: "Sering diputar setelah M83",
    duration: "04:35",
    seconds: 275,
    gradient: "linear-gradient(135deg, #fb923c, #db2777)",
  },
  {
    id: "rec-4",
    title: "A Real Hero",
    artist: "College & Electric Youth",
    source: "YT Music",
    reason: "Rekomendasi Radio YT Music",
    duration: "04:27",
    seconds: 267,
    gradient: "linear-gradient(135deg, #6366f1, #10b981)",
  },
];

const INITIAL_PLAYLISTS = [
  {
    id: "pl-1",
    name: "Chill Lo-Fi Study",
    count: 18,
    gradient: "linear-gradient(135deg, #7c3aed, #4c1d95)",
  },
  {
    id: "pl-2",
    name: "Gaming Synthwave Mix",
    count: 24,
    gradient: "linear-gradient(135deg, #f59e0b, #b45309)",
  },
  {
    id: "pl-3",
    name: "Late Night Acoustic",
    count: 12,
    gradient: "linear-gradient(135deg, #ec4899, #7c3aed)",
  },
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
    desc: "Buka discord.com/developers/applications, klik New Application, masuk ke tab Bot, lalu klik Reset Token dan salin token bot Anda.",
  },
  {
    id: "step-2",
    title: "2. Aktifkan Privileged Gateway Intents",
    desc: "Di halaman Bot yang sama, aktifkan Message Content Intent dan Server Members Intent, lalu klik Save Changes agar bot bisa membaca perintah dan status voice.",
  },
  {
    id: "step-3",
    title: "3. Undang Bot ke Server Discord Anda",
    desc: "Buka menu OAuth2 -> URL Generator, centang scope bot dan applications.commands, pilih permission Connect, Speak, Send Messages, dan Embed Links, lalu buka URL tersebut.",
  },
  {
    id: "step-4",
    title: "4. Simpan Token & Target Channel di AetherBot",
    desc: "Masukkan Token Bot, nama Server, dan Voice Channel (misalnya #musik-chill) ke menu Bot Config. Data disimpan lokal di perangkat Anda.",
    actionType: "config",
    actionLabel: "Buka Bot Config",
  },
  {
    id: "step-5",
    title: "5. Masuk Voice Channel, Nyalakan Bot & Putar Lagu",
    desc: "Gabung ke Voice Channel di Discord, klik Start Bot (Go Online) di AetherBot, lalu paste link YouTube / YT Music atau pilih lagu dari YT Music Quick Picks.",
    actionType: "start",
    actionLabel: "Nyalakan Bot & ke YT Music",
  },
];

function formatTime(sec) {
  const m = Math.floor(sec / 60);
  const s = Math.floor(sec % 60);
  return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
}

export default function App() {
  const [botOnline, setBotOnline] = useState(false);
  const [activeTab, setActiveTab] = useState("home"); // home | queue | playlists | equalizer
  const [nowPlayingExpanded, setNowPlayingExpanded] = useState(false);
  const [configOpen, setConfigOpen] = useState(false);

  const [guildName, setGuildName] = useState(
    () => localStorage.getItem("ab_guild") || "Komunitas Gaming"
  );
  const [voiceChannel, setVoiceChannel] = useState(
    () => localStorage.getItem("ab_voice") || "#musik-chill"
  );
  const [botToken, setBotToken] = useState(
    () => localStorage.getItem("ab_token") || ""
  );

  const [linkInput, setLinkInput] = useState("");
  const [searchFocused, setSearchFocused] = useState(false);
  const linkInputRef = useRef(null);
  const searchFormRef = useRef(null);
  const [statusMessage, setStatusMessage] = useState("");
  const [errorMessage, setErrorMessage] = useState("");

  const allCatalog = [...YT_MUSIC_PICKS, ...YT_MUSIC_RECOMMENDATIONS];
  const trimmedQuery = linkInput.trim();
  const isUrlQuery = /^https?:\/\//i.test(trimmedQuery);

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

  const [currentTrack, setCurrentTrack] = useState({
    id: "np-0",
    title: "Midnight City",
    artist: "M83",
    source: "YT Music",
    requester: "@arib",
    duration: "03:54",
    seconds: 234,
    gradient: "linear-gradient(150deg, #f472b6, #8b5cf6 55%, #1e1b4b)",
  });
  const [isPlaying, setIsPlaying] = useState(false);
  const [progress, setProgress] = useState(102);
  const [volume, setVolume] = useState(75);
  const [loopMode, setLoopMode] = useState("queue"); // off | song | queue
  const [shuffle, setShuffle] = useState(false);

  const [queue, setQueue] = useState(YT_MUSIC_PICKS.slice(0, 3));
  const [eqPreset, setEqPreset] = useState("Normal");
  const [eqBands, setEqBands] = useState(PRESET_VALUES.Normal);
  const [doneSteps, setDoneSteps] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem("ab_guide_done") || "[]");
    } catch {
      return [];
    }
  });

  const toggleGuideStep = (id) => {
    setDoneSteps((prev) => {
      const next = prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id];
      localStorage.setItem("ab_guide_done", JSON.stringify(next));
      return next;
    });
  };

  // Sync initial bot status from Rust backend when running in Tauri
  useEffect(() => {
    if (typeof window !== "undefined" && "__TAURI_INTERNALS__" in window) {
      invoke("get_bot_status")
        .then((status) => {
          setBotOnline(Boolean(status?.online));
        })
        .catch(() => {});
    }
  }, []);

  // Playback progress ticker when playing & bot online
  useEffect(() => {
    if (!isPlaying || !botOnline) return;
    const timer = setInterval(() => {
      setProgress((prev) => {
        if (prev + 1 >= currentTrack.seconds) {
          return 0;
        }
        return prev + 1;
      });
    }, 1000);
    return () => clearInterval(timer);
  }, [isPlaying, botOnline, currentTrack.seconds]);

  // Escape closes expanded Now Playing, Bot Config, or search glass dropdown
  useEffect(() => {
    const onKeyDown = (e) => {
      if (e.key === "Escape") {
        if (configOpen) setConfigOpen(false);
        else if (searchFocused) setSearchFocused(false);
        else if (nowPlayingExpanded) setNowPlayingExpanded(false);
      }
    };
    const onPointerDown = (e) => {
      if (searchFormRef.current && !searchFormRef.current.contains(e.target)) {
        setSearchFocused(false);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    window.addEventListener("pointerdown", onPointerDown);
    return () => {
      window.removeEventListener("keydown", onKeyDown);
      window.removeEventListener("pointerdown", onPointerDown);
    };
  }, [configOpen, searchFocused, nowPlayingExpanded]);

  const cycleLoop = () => {
    setLoopMode((m) => (m === "off" ? "song" : m === "song" ? "queue" : "off"));
  };

  const playTrackNow = (track, expandPlayer = true) => {
    if (!botOnline) {
      setErrorMessage("Bot sedang OFF. Nyalakan Bot Engine dulu untuk memutar lagu.");
      return;
    }
    setErrorMessage("");
    setCurrentTrack({ ...track, requester: "@arib" });
    setProgress(0);
    setIsPlaying(true);
    if (expandPlayer) {
      setNowPlayingExpanded(true);
    }
  };

  const isTauri = typeof window !== "undefined" && "__TAURI_INTERNALS__" in window;

  const toggleBotEngine = async () => {
    const nextOnline = !botOnline;
    if (isTauri) {
      try {
        if (nextOnline) {
          await invoke("start_bot", {
            token: botToken,
            guildName,
            voiceChannel,
          });
        } else {
          await invoke("stop_bot");
        }
      } catch (err) {
        setErrorMessage(String(err));
        return;
      }
    }
    setBotOnline(nextOnline);
    setStatusMessage(
      nextOnline ? "Bot dinyalakan (Online)." : "Bot dimatikan (Offline)."
    );
  };

  const addToQueue = async (track) => {
    setErrorMessage("");
    if (isTauri) {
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
    setQueue((prev) => [...prev, { ...track, uid: `${track.id}-${Date.now()}` }]);
    setStatusMessage(`Ditambahkan ke antrean: ${track.title}`);
  };

  const handleSkip = () => {
    if (queue.length === 0) {
      setStatusMessage("Antrean kosong. Tambahkan lagu dari YT Music atau paste link.");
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
    if (!botOnline) {
      setErrorMessage("Bot sedang OFF. Nyalakan Bot Engine dulu sebelum memutar link.");
      return;
    }
    setErrorMessage("");
    const isUrl = /^https?:\/\//i.test(raw);
    const source = raw.includes("music.youtube")
      ? "YT Music"
      : raw.includes("spotify")
      ? "Spotify"
      : isUrl
      ? "YouTube URL"
      : "YT Music Search";

    const newTrack = {
      id: `link-${Date.now()}`,
      title: isUrl ? `Stream (${source})` : raw,
      artist: isUrl ? raw.slice(0, 34) : "Direct Request",
      source,
      duration: "03:45",
      seconds: 225,
      gradient: "linear-gradient(135deg, #8b5cf6, #f59e0b)",
    };
    playTrackNow(newTrack, true);
    setLinkInput("");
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
    <div className="np-glass-inner">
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

      <div className="np-art-large" style={{ background: currentTrack.gradient }}>
        <Activity size={48} color="#ffffff" />
      </div>

      <div className="np-meta">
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
          style={{ color: shuffle ? "var(--accent-amber)" : "#e2d9f3" }}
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
          className="glass-orb-pause"
          aria-label={isPlaying ? "Pause lagu" : "Putar lagu"}
          onClick={() => setIsPlaying((p) => !p)}
        >
          {isPlaying ? <Pause size={24} /> : <Play size={24} />}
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
          style={{ color: loopMode !== "off" ? "var(--accent-amber)" : "#e2d9f3" }}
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
        <Volume2 size={18} color="#e2d9f3" />
        <input
          type="range"
          min={0}
          max={100}
          value={volume}
          aria-label="Volume"
          onChange={(e) => setVolume(Number(e.target.value))}
        />
        <span style={{ fontSize: 12, color: "#e2d9f3", minWidth: 34 }}>{volume}%</span>
      </div>
    </div>
  );

  return (
    <div className="app-shell">
      {/* PC Sidebar */}
      <aside className="sidebar" aria-label="Navigasi utama">
        <div className="brand-row">
          <div className="brand-badge">
            <Activity size={20} />
          </div>
          <div>
            <h1 className="brand-title">AetherBot</h1>
            <p className="brand-sub">Embedded Rust (.exe / .apk)</p>
          </div>
        </div>

        <div className="bot-power-card">
          <div className="bot-status-line">
            <span className={`status-dot ${botOnline ? "" : "offline"}`} />
            <span>Bot Engine: {botOnline ? "ONLINE" : "OFFLINE"}</span>
          </div>
          <p className="bot-meta">Voice: {voiceChannel}</p>
          <p className="bot-meta">Tray mode active on close</p>
          <button
            type="button"
            className={`btn-power ${botOnline ? "online" : "offline"}`}
            onClick={toggleBotEngine}
          >
            <Power size={15} />
            <span>{botOnline ? "Stop Bot (Go Offline)" : "Start Bot (Go Online)"}</span>
          </button>
        </div>

        <nav className="sidebar-nav">
          <button
            type="button"
            className={`nav-item ${activeTab === "home" ? "active" : ""}`}
            onClick={() => setActiveTab("home")}
          >
            <Home size={16} />
            <span>Home & YT Music</span>
          </button>
          <button
            type="button"
            className={`nav-item ${activeTab === "queue" ? "active" : ""}`}
            onClick={() => setActiveTab("queue")}
          >
            <BarChart2 size={16} />
            <span>Now Playing Queue ({queue.length})</span>
          </button>
          <button
            type="button"
            className={`nav-item ${activeTab === "playlists" ? "active" : ""}`}
            onClick={() => setActiveTab("playlists")}
          >
            <Folder size={16} />
            <span>Saved Playlists</span>
          </button>
          <button
            type="button"
            className={`nav-item ${activeTab === "equalizer" ? "active" : ""}`}
            onClick={() => setActiveTab("equalizer")}
          >
            <Activity size={16} />
            <span>Equalizer & Filters</span>
          </button>
          <button
            type="button"
            className={`nav-item ${activeTab === "guide" ? "active" : ""}`}
            onClick={() => setActiveTab("guide")}
          >
            <BookOpen size={16} />
            <span>Setup & Panduan</span>
          </button>
          <button
            type="button"
            className="nav-item"
            onClick={() => setConfigOpen(true)}
          >
            <Shield size={16} />
            <span>Bot Config (Token)</span>
          </button>
        </nav>
      </aside>

      {/* Main Column */}
      <main className="main-col">
        {/* Mobile Header */}
        <header className="mobile-only-header">
          <div className="brand-row" style={{ padding: 0 }}>
            <div className="brand-badge" style={{ width: 34, height: 34, borderRadius: 17 }}>
              <Activity size={18} />
            </div>
            <span style={{ fontSize: 16, fontWeight: 700 }}>AetherBot</span>
          </div>
          <button
            type="button"
            className={`mobile-bot-pill ${botOnline ? "" : "offline"}`}
            onClick={toggleBotEngine}
          >
            <span className={`status-dot ${botOnline ? "" : "offline"}`} />
            <span>
              {botOnline ? `Bot: ON | ${voiceChannel}` : "Bot: OFF (Tap Start)"}
            </span>
          </button>
        </header>

        {/* Search / Paste Link Topbar */}
        <div className="topbar">
          <form className="link-form" ref={searchFormRef} onSubmit={handleLinkSubmit}>
            <div className="link-input-wrap">
              <Search size={16} color="#a39bb5" />
              <input
                ref={linkInputRef}
                type="text"
                value={linkInput}
                onFocus={() => setSearchFocused(true)}
                onChange={(e) => {
                  setLinkInput(e.target.value);
                  setSearchFocused(true);
                }}
                placeholder="Paste YouTube / YT Music / Spotify link or search..."
                aria-label="Paste link atau cari lagu"
              />
              {linkInput && (
                <button
                  type="button"
                  aria-label="Bersihkan pencarian"
                  onClick={() => setLinkInput("")}
                  style={{ color: "#a39bb5", display: "grid", placeItems: "center" }}
                >
                  <X size={16} />
                </button>
              )}
            </div>
            <button type="submit" className="btn-play-link">
              Play
            </button>

            {searchFocused && !isUrlQuery && (
              <div className="search-glass-dropdown" role="listbox" aria-label="Saran lagu YT Music">
                <div className="search-glass-label">
                  {trimmedQuery ? "Hasil & Saran Mendekati" : "Rekomendasi YT Music"}
                </div>
                {searchSuggestions.map((track) => (
                  <div className="search-glass-row" key={track.id}>
                    <button
                      type="button"
                      className="track-row-main"
                      onClick={() => {
                        setSearchFocused(false);
                        setLinkInput("");
                        playTrackNow(track, true);
                      }}
                    >
                      <div
                        className="track-thumb"
                        style={{ width: 38, height: 38, background: track.gradient }}
                      >
                        <Play size={14} />
                      </div>
                      <div className="track-info">
                        <p className="track-title" style={{ fontSize: 13 }}>{track.title}</p>
                        <p className="track-sub" style={{ fontSize: 11 }}>
                          {track.artist} | {track.reason || track.source} | {track.duration}
                        </p>
                      </div>
                    </button>
                    <button
                      type="button"
                      className="btn-circle-action"
                      style={{ width: 36, height: 36 }}
                      aria-label={`Tambah ${track.title} ke antrean`}
                      onClick={() => addToQueue(track)}
                    >
                      <Plus size={16} />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </form>

          <div className="server-pill">
            <span>Server: {guildName}</span>
          </div>
        </div>

        {/* Mobile Category Pills */}
        <div className="mobile-pills" role="tablist" aria-label="Kategori konten">
          <button
            type="button"
            className={`mobile-pill ${activeTab === "home" ? "active" : ""}`}
            onClick={() => setActiveTab("home")}
          >
            YT Music
          </button>
          <button
            type="button"
            className={`mobile-pill ${activeTab === "queue" ? "active" : ""}`}
            onClick={() => setActiveTab("queue")}
          >
            Queue ({queue.length})
          </button>
          <button
            type="button"
            className={`mobile-pill ${activeTab === "playlists" ? "active" : ""}`}
            onClick={() => setActiveTab("playlists")}
          >
            Playlists
          </button>
          <button
            type="button"
            className={`mobile-pill ${activeTab === "equalizer" ? "active" : ""}`}
            onClick={() => setActiveTab("equalizer")}
          >
            Equalizer
          </button>
          <button
            type="button"
            className={`mobile-pill ${activeTab === "guide" ? "active" : ""}`}
            onClick={() => setActiveTab("guide")}
          >
            Panduan
          </button>
        </div>

        <section className="main-content">
          {errorMessage && (
            <div className="toast-banner" style={{ borderColor: "var(--status-danger)" }}>
              <span>{errorMessage}</span>
              <button
                type="button"
                aria-label="Tutup pesan error"
                onClick={() => setErrorMessage("")}
              >
                <X size={16} />
              </button>
            </div>
          )}

          {statusMessage && !errorMessage && (
            <div className="toast-banner">
              <span>{statusMessage}</span>
              <button
                type="button"
                aria-label="Tutup notifikasi"
                onClick={() => setStatusMessage("")}
              >
                <X size={16} />
              </button>
            </div>
          )}

          {activeTab === "home" && (
            <>
              <div className="section-header">
                <div>
                  <h2 className="section-title">YT Music Quick Picks</h2>
                  <p className="section-sub">
                    Tap lagu untuk langsung memutar dan membuka layar Now Playing
                  </p>
                </div>
              </div>
              <div className="track-list">
                {YT_MUSIC_PICKS.map((track) => (
                  <div className="track-row" key={track.id}>
                    <button
                      type="button"
                      className="track-row-main"
                      onClick={() => playTrackNow(track, true)}
                    >
                      <div className="track-thumb" style={{ background: track.gradient }}>
                        <Play size={16} />
                      </div>
                      <div className="track-info">
                        <p className="track-title">{track.title}</p>
                        <p className="track-sub">
                          {track.artist} | {track.source} | {track.duration}
                        </p>
                      </div>
                    </button>
                    <button
                      type="button"
                      className="btn-circle-action"
                      aria-label={`Tambah ${track.title} ke antrean`}
                      onClick={() => addToQueue(track)}
                    >
                      <Plus size={18} />
                    </button>
                  </div>
                ))}
              </div>
            </>
          )}

          {activeTab === "queue" && (
            <>
              <div className="section-header">
                <div>
                  <h2 className="section-title">Up Next Queue ({queue.length})</h2>
                  <p className="section-sub">Loop Mode: {loopMode}</p>
                </div>
                {queue.length > 0 && (
                  <button
                    type="button"
                    style={{ color: "var(--accent-amber)", fontSize: 12, fontWeight: 600 }}
                    onClick={() => setQueue([])}
                  >
                    Clear Queue
                  </button>
                )}
              </div>
              {queue.length === 0 ? (
                <div className="eq-card">
                  <p style={{ margin: 0, color: "var(--text-secondary)", fontSize: 13 }}>
                    Antrean masih kosong. Tambahkan lagu dari tab YT Music atau paste link di atas.
                  </p>
                </div>
              ) : (
                <div className="track-list">
                  {queue.map((item, idx) => (
                    <div className="track-row" key={item.uid || `${item.id}-${idx}`}>
                      <button
                        type="button"
                        className="track-row-main"
                        onClick={() => playTrackNow(item, true)}
                      >
                        <div className="track-thumb" style={{ background: item.gradient }}>
                          <span style={{ fontSize: 13, fontWeight: 700 }}>
                            {String(idx + 1).padStart(2, "0")}
                          </span>
                        </div>
                        <div className="track-info">
                          <p className="track-title">{item.title}</p>
                          <p className="track-sub">
                            {item.artist} | {item.duration}
                          </p>
                        </div>
                      </button>
                      <button
                        type="button"
                        className="btn-circle-action"
                        aria-label={`Hapus ${item.title} dari antrean`}
                        onClick={() =>
                          setQueue((prev) => prev.filter((_, i) => i !== idx))
                        }
                      >
                        <Trash2 size={16} />
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </>
          )}

          {activeTab === "playlists" && (
            <>
              <div className="section-header">
                <div>
                  <h2 className="section-title">Saved Playlists</h2>
                  <p className="section-sub">Format lokal kompatibel dengan folder playlists/</p>
                </div>
              </div>
              <div className="track-list">
                {INITIAL_PLAYLISTS.map((pl) => (
                  <div className="track-row" key={pl.id}>
                    <div className="track-row-main">
                      <div className="track-thumb" style={{ background: pl.gradient }}>
                        <Folder size={18} />
                      </div>
                      <div className="track-info">
                        <p className="track-title">{pl.name}</p>
                        <p className="track-sub">{pl.count} Songs | playlists/</p>
                      </div>
                    </div>
                    <button
                      type="button"
                      className="btn-circle-action"
                      aria-label={`Muat playlist ${pl.name}`}
                      onClick={() => {
                        setQueue(YT_MUSIC_PICKS);
                        setActiveTab("queue");
                        setStatusMessage(`Playlist "${pl.name}" dimuat ke antrean.`);
                      }}
                    >
                      <Play size={16} />
                    </button>
                  </div>
                ))}
              </div>
            </>
          )}

          {activeTab === "equalizer" && (
            <div className="eq-card">
              <div className="section-header">
                <h2 className="section-title">Equalizer & Filters</h2>
              </div>
              <div className="preset-row">
                {Object.keys(PRESET_VALUES).map((preset) => (
                  <button
                    key={preset}
                    type="button"
                    className={`chip-btn ${eqPreset === preset ? "active" : ""}`}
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
            <>
              <div className="section-header">
                <div>
                  <h2 className="section-title">Panduan Setup Bot (Dari Awal Sampai Jalan)</h2>
                  <p className="section-sub">
                    Selesai {doneSteps.length} dari {SETUP_STEPS.length} langkah
                  </p>
                </div>
              </div>
              <div className="guide-list">
                {SETUP_STEPS.map((step, index) => {
                  const isDone = doneSteps.includes(step.id);
                  return (
                    <div className={`guide-card ${isDone ? "done" : ""}`} key={step.id}>
                      <button
                        type="button"
                        className="guide-check"
                        aria-label={`Tandai ${step.title} selesai`}
                        onClick={() => toggleGuideStep(step.id)}
                      >
                        {isDone ? <Check size={18} /> : index + 1}
                      </button>
                      <div className="guide-body">
                        <h3>{step.title}</h3>
                        <p>{step.desc}</p>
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
                              if (!botOnline) {
                                await toggleBotEngine();
                              }
                              setActiveTab("home");
                            }}
                          >
                            {step.actionLabel}
                          </button>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            </>
          )}
        </section>

        {/* Mini-Player Bar at Bottom */}
        <div className="mini-player-dock" role="region" aria-label="Mini Player">
          <button
            type="button"
            className="mini-expand-btn"
            onClick={() => setNowPlayingExpanded(true)}
            aria-label="Buka layar penuh Now Playing"
          >
            <div className="mini-thumb" style={{ background: currentTrack.gradient }}>
              <Activity size={18} color="#ffffff" />
            </div>
            <div className="track-info">
              <p className="track-title">{currentTrack.title}</p>
              <p className="track-sub">
                {currentTrack.artist} | {formatTime(progress)} / {currentTrack.duration}
              </p>
            </div>
          </button>
          <button
            type="button"
            className="mini-pause-amber"
            aria-label={isPlaying ? "Pause" : "Play"}
            onClick={() => setIsPlaying((p) => !p)}
          >
            {isPlaying ? <Pause size={18} /> : <Play size={18} />}
          </button>
          <button
            type="button"
            className="icon-btn-44"
            aria-label="Lagu berikutnya"
            onClick={handleSkip}
          >
            <ChevronRight size={20} />
          </button>
        </div>
      </main>

      {/* Right Liquid Glass Now Playing Panel (PC) */}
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
          className="taskbar-circle"
          aria-label="Cari atau Paste Link"
          onClick={() => {
            setConfigOpen(false);
            setActiveTab("home");
            setTimeout(() => {
              linkInputRef.current?.scrollIntoView({ behavior: "smooth", block: "center" });
              linkInputRef.current?.focus();
            }, 50);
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

      {/* Mobile Full-Screen Liquid Glass Now Playing Overlay */}
      <div
        className={`mobile-np-overlay ${nowPlayingExpanded ? "open" : ""}`}
        role="dialog"
        aria-modal="true"
        aria-label="Now Playing"
      >
        {renderNowPlayingContent(true)}
      </div>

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
            <button type="submit" className="btn-play-link" style={{ width: "100%" }}>
              Simpan Konfigurasi
            </button>
          </form>
        </div>
      )}
    </div>
  );
}
