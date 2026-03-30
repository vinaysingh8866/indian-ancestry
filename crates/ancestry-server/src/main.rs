mod error;
mod routes;
mod state;
mod ws;

use std::path::PathBuf;
use std::sync::Arc;

use axum::Router;
use tokio::sync::RwLock;
use tower_http::cors::{Any, CorsLayer};
use tower_http::services::ServeDir;
use tracing::info;
use tracing_subscriber::EnvFilter;

use ancestry_pipeline::Pipeline;
use state::AppState;

#[tokio::main]
async fn main() {
    // Initialize tracing
    tracing_subscriber::fmt()
        .with_env_filter(
            EnvFilter::try_from_default_env()
                .unwrap_or_else(|_| EnvFilter::new("info,ancestry_server=debug")),
        )
        .init();

    info!("Starting Indian Ancestry Deconvolution Server");

    // Create application state (support env var overrides)
    let data_dir = PathBuf::from(std::env::var("DATA_DIR").unwrap_or_else(|_| "data".to_string()));
    let results_dir = PathBuf::from(std::env::var("RESULTS_DIR").unwrap_or_else(|_| "results".to_string()));

    // Ensure directories exist
    let _ = std::fs::create_dir_all(&data_dir);
    let _ = std::fs::create_dir_all(&results_dir);

    let pipeline = Pipeline::new();

    let state = AppState {
        pipeline: Arc::new(RwLock::new(pipeline)),
        data_dir,
        results_dir,
    };

    // Build the router
    let api_routes = routes::build_routes();

    let cors = CorsLayer::new()
        .allow_origin(Any)
        .allow_methods(Any)
        .allow_headers(Any);

    let app = Router::new()
        .nest("/api", api_routes)
        .route("/api/pipeline/ws", axum::routing::get(ws::ws_handler))
        .fallback_service(ServeDir::new(
            std::env::var("STATIC_DIR").unwrap_or_else(|_| "frontend/dist".to_string()),
        ))
        .layer(cors)
        .with_state(state);

    // Start the server
    let addr = std::env::var("LISTEN_ADDR").unwrap_or_else(|_| "0.0.0.0:3001".to_string());
    let addr = addr.as_str();
    info!("Listening on {}", addr);

    let listener = tokio::net::TcpListener::bind(addr)
        .await
        .expect("Failed to bind to address");

    axum::serve(listener, app)
        .await
        .expect("Server failed");
}
