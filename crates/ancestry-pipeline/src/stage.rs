use anyhow::Result;
use serde::{Deserialize, Serialize};
use tokio::sync::broadcast;

use crate::pipeline::PipelineStage;

/// Log level for stage updates.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum LogLevel {
    Debug,
    Info,
    Warn,
    Error,
}

/// A progress update from a pipeline stage.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct StageUpdate {
    /// Which stage this update is from.
    pub stage: PipelineStage,
    /// Progress from 0.0 to 1.0.
    pub progress: f32,
    /// Human-readable status message.
    pub message: String,
    /// Log level.
    pub level: LogLevel,
}

/// Trait for pipeline stages.
#[async_trait::async_trait]
pub trait Stage {
    /// Execute this pipeline stage.
    ///
    /// Send progress updates via the broadcast sender.
    /// Returns Ok(()) on success, Err on failure.
    async fn execute(&self, tx: broadcast::Sender<StageUpdate>) -> Result<()>;
}
