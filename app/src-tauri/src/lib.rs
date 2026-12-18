use serde::{Deserialize, Serialize};
use serenity::all::{Client, Context, EventHandler, GatewayIntents, Ready};
use serenity::async_trait;
use std::sync::Arc;
use tokio::sync::{oneshot, RwLock};

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct TrackItem {
    pub id: String,
    pub title: String,
    pub artist: String,
    pub source: String,
    pub duration: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct BotStatus {
    pub online: bool,
    pub bot_tag: Option<String>,
    pub guild_name: String,
    pub voice_channel: String,
    pub last_error: Option<String>,
}

struct SharedBotState {
    online: bool,
    bot_tag: Option<String>,
    guild_name: String,
    voice_channel: String,
    last_error: Option<String>,
    shutdown_tx: Option<oneshot::Sender<()>>,
    queue: Vec<TrackItem>,
}

impl Default for SharedBotState {
    fn default() -> Self {
        Self {
            online: false,
            bot_tag: None,
            guild_name: "Komunitas Gaming".to_string(),
            voice_channel: "#musik-chill".to_string(),
            last_error: None,
            shutdown_tx: None,
            queue: Vec::new(),
        }
    }
}

pub struct AppState(Arc<RwLock<SharedBotState>>);

struct DiscordHandler {
    state: Arc<RwLock<SharedBotState>>,
}

#[async_trait]
impl EventHandler for DiscordHandler {
    async fn ready(&self, _ctx: Context, ready: Ready) {
        let mut guard = self.state.write().await;
        guard.online = true;
        guard.bot_tag = Some(ready.user.name.clone());
        guard.last_error = None;
    }
}

#[tauri::command]
async fn get_bot_status(state: tauri::State<'_, AppState>) -> Result<BotStatus, String> {
    let guard = state.0.read().await;
    Ok(BotStatus {
        online: guard.online,
        bot_tag: guard.bot_tag.clone(),
        guild_name: guard.guild_name.clone(),
        voice_channel: guard.voice_channel.clone(),
        last_error: guard.last_error.clone(),
    })
}

#[tauri::command]
async fn start_bot(
    token: String,
    guild_name: String,
    voice_channel: String,
    state: tauri::State<'_, AppState>,
) -> Result<BotStatus, String> {
    let trimmed = token.trim().to_string();
    if trimmed.is_empty() {
        return Err("Token bot Discord masih kosong. Isi dulu di menu Bot Config.".to_string());
    }

    {
        let mut guard = state.0.write().await;
        if let Some(tx) = guard.shutdown_tx.take() {
            let _ = tx.send(());
        }
        guard.guild_name = guild_name.clone();
        guard.voice_channel = voice_channel.clone();
        guard.last_error = None;
    }

    let intents = GatewayIntents::GUILDS
        | GatewayIntents::GUILD_MESSAGES
        | GatewayIntents::GUILD_VOICE_STATES
        | GatewayIntents::MESSAGE_CONTENT;

    let handler = DiscordHandler {
        state: Arc::clone(&state.0),
    };

    let mut client = Client::builder(&trimmed, intents)
        .event_handler(handler)
        .await
        .map_err(|e| format!("Gagal inisialisasi Discord client: {e}"))?;

    let shard_manager = Arc::clone(&client.shard_manager);
    let (tx, rx) = oneshot::channel::<()>();

    {
        let mut guard = state.0.write().await;
        guard.shutdown_tx = Some(tx);
        guard.online = true;
    }

    let shared_clone = Arc::clone(&state.0);
    tokio::spawn(async move {
        tokio::select! {
            res = client.start() => {
                if let Err(err) = res {
                    let mut guard = shared_clone.write().await;
                    guard.online = false;
                    guard.last_error = Some(format!("Discord gateway error: {err}"));
                }
            }
            _ = rx => {
                shard_manager.shutdown_all().await;
                let mut guard = shared_clone.write().await;
                guard.online = false;
                guard.bot_tag = None;
            }
        }
    });

    get_bot_status(state).await
}

#[tauri::command]
async fn stop_bot(state: tauri::State<'_, AppState>) -> Result<BotStatus, String> {
    let mut guard = state.0.write().await;
    if let Some(tx) = guard.shutdown_tx.take() {
        let _ = tx.send(());
    }
    guard.online = false;
    guard.bot_tag = None;
    Ok(BotStatus {
        online: false,
        bot_tag: None,
        guild_name: guard.guild_name.clone(),
        voice_channel: guard.voice_channel.clone(),
        last_error: guard.last_error.clone(),
    })
}

#[tauri::command]
async fn enqueue_track(
    track: TrackItem,
    state: tauri::State<'_, AppState>,
) -> Result<Vec<TrackItem>, String> {
    let mut guard = state.0.write().await;
    guard.queue.push(track);
    Ok(guard.queue.clone())
}

#[tauri::command]
async fn get_queue(state: tauri::State<'_, AppState>) -> Result<Vec<TrackItem>, String> {
    let guard = state.0.read().await;
    Ok(guard.queue.clone())
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .manage(AppState(Arc::new(RwLock::new(SharedBotState::default()))))
        .invoke_handler(tauri::generate_handler![
            get_bot_status,
            start_bot,
            stop_bot,
            enqueue_track,
            get_queue
        ])
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}
