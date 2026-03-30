use axum::extract::ws::{Message, WebSocket, WebSocketUpgrade};
use axum::extract::State;
use axum::response::IntoResponse;
use tracing::{error, info};

use crate::state::AppState;

/// WebSocket handler for pipeline progress updates.
///
/// Clients connect to /api/pipeline/ws and receive JSON-encoded StageUpdate
/// messages as the pipeline progresses.
pub async fn ws_handler(
    ws: WebSocketUpgrade,
    State(state): State<AppState>,
) -> impl IntoResponse {
    ws.on_upgrade(move |socket| handle_socket(socket, state))
}

async fn handle_socket(mut socket: WebSocket, state: AppState) {
    info!("WebSocket client connected");

    // Subscribe to pipeline updates
    let mut rx = {
        let pipeline = state.pipeline.read().await;
        pipeline.subscribe()
    };

    // Send updates to the client as they arrive
    loop {
        tokio::select! {
            // Receive from pipeline broadcast channel
            result = rx.recv() => {
                match result {
                    Ok(update) => {
                        match serde_json::to_string(&update) {
                            Ok(json) => {
                                if socket.send(Message::Text(json.into())).await.is_err() {
                                    info!("WebSocket client disconnected");
                                    break;
                                }
                            }
                            Err(e) => {
                                error!("Failed to serialize update: {}", e);
                            }
                        }
                    }
                    Err(tokio::sync::broadcast::error::RecvError::Lagged(n)) => {
                        info!("WebSocket client lagged, skipped {} messages", n);
                    }
                    Err(tokio::sync::broadcast::error::RecvError::Closed) => {
                        info!("Pipeline broadcast channel closed");
                        break;
                    }
                }
            }
            // Receive from WebSocket (handle client messages or disconnection)
            msg = socket.recv() => {
                match msg {
                    Some(Ok(Message::Close(_))) | None => {
                        info!("WebSocket client disconnected");
                        break;
                    }
                    Some(Ok(Message::Ping(data))) => {
                        if socket.send(Message::Pong(data)).await.is_err() {
                            break;
                        }
                    }
                    Some(Ok(_)) => {
                        // Ignore other messages from client
                    }
                    Some(Err(e)) => {
                        error!("WebSocket error: {}", e);
                        break;
                    }
                }
            }
        }
    }
}
