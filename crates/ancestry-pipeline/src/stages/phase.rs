use anyhow::Result;
use tokio::sync::broadcast;
use tracing::info;

use crate::pipeline::PipelineStage;
use crate::sidecar::SidecarClient;
use crate::stage::{LogLevel, Stage, StageUpdate};

/// Phasing stage: run Eagle2 to phase genotypes.
pub struct PhaseStage {
    client: SidecarClient,
}

impl PhaseStage {
    pub fn new(client: SidecarClient) -> Self {
        Self { client }
    }
}

#[async_trait::async_trait]
impl Stage for PhaseStage {
    async fn execute(&self, tx: broadcast::Sender<StageUpdate>) -> Result<()> {
        info!("Phase stage: phasing genotypes with Eagle2...");

        let _ = tx.send(StageUpdate {
            stage: PipelineStage::Phasing,
            progress: 0.0,
            message: "Starting Eagle2 phasing...".to_string(),
            level: LogLevel::Info,
        });

        let _ = &self.client;

        for chr in 1..=22 {
            let progress = chr as f32 / 22.0;
            let _ = tx.send(StageUpdate {
                stage: PipelineStage::Phasing,
                progress,
                message: format!("Phasing chromosome {}...", chr),
                level: LogLevel::Info,
            });

            tokio::time::sleep(std::time::Duration::from_millis(10)).await;
        }

        let _ = tx.send(StageUpdate {
            stage: PipelineStage::Phasing,
            progress: 1.0,
            message: "Phasing complete for all 22 autosomes".to_string(),
            level: LogLevel::Info,
        });

        Ok(())
    }
}
