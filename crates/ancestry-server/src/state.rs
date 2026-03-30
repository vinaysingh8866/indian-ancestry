use std::path::PathBuf;
use std::sync::Arc;

use tokio::sync::RwLock;

use ancestry_pipeline::Pipeline;

/// Shared application state.
#[derive(Clone)]
pub struct AppState {
    /// The pipeline orchestrator.
    pub pipeline: Arc<RwLock<Pipeline>>,
    /// Directory containing input data.
    pub data_dir: PathBuf,
    /// Directory containing analysis results.
    pub results_dir: PathBuf,
}
