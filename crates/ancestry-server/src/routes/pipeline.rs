use axum::extract::State;
use axum::routing::{get, post};
use axum::{Json, Router};
use serde_json::{json, Value};

use crate::state::AppState;

pub fn routes() -> Router<AppState> {
    Router::new()
        .route("/pipeline/status", get(get_pipeline_status))
        .route("/pipeline/start", post(start_pipeline))
        .route("/pipeline/stop", post(stop_pipeline))
}

/// GET /api/pipeline/status - Get current pipeline status.
async fn get_pipeline_status(State(state): State<AppState>) -> Json<Value> {
    let pipeline = state.pipeline.read().await;
    let (pipeline_state, stages) = pipeline.get_status();

    let stages_json: Vec<Value> = stages
        .iter()
        .map(|s| {
            json!({
                "stage": s.stage,
                "state": s.state,
                "progress": s.progress,
                "started_at": s.started_at,
                "completed_at": s.completed_at,
                "error": s.error,
            })
        })
        .collect();

    Json(json!({
        "state": pipeline_state,
        "stages": stages_json,
    }))
}

/// POST /api/pipeline/start - Start the analysis pipeline.
async fn start_pipeline(State(state): State<AppState>) -> Json<Value> {
    let mut pipeline = state.pipeline.write().await;
    match pipeline.start() {
        Some(_handle) => Json(json!({
            "message": "Pipeline started",
            "state": "running"
        })),
        None => Json(json!({
            "message": "Pipeline is already running",
            "state": "running"
        })),
    }
}

/// POST /api/pipeline/stop - Stop the analysis pipeline.
async fn stop_pipeline(State(state): State<AppState>) -> Json<Value> {
    let mut pipeline = state.pipeline.write().await;
    pipeline.stop();

    Json(json!({
        "message": "Pipeline stop requested",
        "state": "idle"
    }))
}
