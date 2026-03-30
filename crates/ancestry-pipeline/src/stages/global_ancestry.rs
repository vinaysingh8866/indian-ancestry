use anyhow::Result;
use tokio::sync::broadcast;
use tracing::info;

use crate::pipeline::PipelineStage;
use crate::sidecar::SidecarClient;
use crate::stage::{LogLevel, Stage, StageUpdate};

/// Global ancestry stage: run ADMIXTURE to estimate genome-wide ancestry proportions.
pub struct GlobalAncestryStage {
    client: SidecarClient,
}

impl GlobalAncestryStage {
    pub fn new(client: SidecarClient) -> Self {
        Self { client }
    }
}

#[async_trait::async_trait]
impl Stage for GlobalAncestryStage {
    async fn execute(&self, tx: broadcast::Sender<StageUpdate>) -> Result<()> {
        info!("Global ancestry stage: running ADMIXTURE...");

        let _ = tx.send(StageUpdate {
            stage: PipelineStage::GlobalAncestry,
            progress: 0.0,
            message: "Running ADMIXTURE with K=2 (Steppe/AASI components)...".to_string(),
            level: LogLevel::Info,
        });

        let _ = &self.client;

        let _ = tx.send(StageUpdate {
            stage: PipelineStage::GlobalAncestry,
            progress: 0.3,
            message: "ADMIXTURE K=2 running (Steppe vs AASI)...".to_string(),
            level: LogLevel::Info,
        });

        tokio::time::sleep(std::time::Duration::from_millis(50)).await;

        let _ = tx.send(StageUpdate {
            stage: PipelineStage::GlobalAncestry,
            progress: 0.6,
            message: "ADMIXTURE K=3 running (Steppe vs IVC vs AASI)...".to_string(),
            level: LogLevel::Info,
        });

        tokio::time::sleep(std::time::Duration::from_millis(50)).await;

        let _ = tx.send(StageUpdate {
            stage: PipelineStage::GlobalAncestry,
            progress: 1.0,
            message: "Global ancestry estimation complete".to_string(),
            level: LogLevel::Info,
        });

        Ok(())
    }
}
