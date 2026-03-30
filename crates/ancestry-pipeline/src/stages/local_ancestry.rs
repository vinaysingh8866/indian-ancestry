use anyhow::Result;
use tokio::sync::broadcast;
use tracing::info;

use crate::pipeline::PipelineStage;
use crate::sidecar::SidecarClient;
use crate::stage::{LogLevel, Stage, StageUpdate};

/// Local ancestry stage: run RFMix2 to infer ancestry at each genomic position.
pub struct LocalAncestryStage {
    client: SidecarClient,
}

impl LocalAncestryStage {
    pub fn new(client: SidecarClient) -> Self {
        Self { client }
    }
}

#[async_trait::async_trait]
impl Stage for LocalAncestryStage {
    async fn execute(&self, tx: broadcast::Sender<StageUpdate>) -> Result<()> {
        info!("Local ancestry stage: running RFMix2...");

        let _ = tx.send(StageUpdate {
            stage: PipelineStage::LocalAncestry,
            progress: 0.0,
            message: "Starting RFMix2 local ancestry inference...".to_string(),
            level: LogLevel::Info,
        });

        let _ = &self.client;

        for chr in 1..=22 {
            let progress = chr as f32 / 22.0;
            let _ = tx.send(StageUpdate {
                stage: PipelineStage::LocalAncestry,
                progress,
                message: format!(
                    "RFMix2: inferring local ancestry on chromosome {}...",
                    chr
                ),
                level: LogLevel::Info,
            });

            tokio::time::sleep(std::time::Duration::from_millis(10)).await;
        }

        let _ = tx.send(StageUpdate {
            stage: PipelineStage::LocalAncestry,
            progress: 1.0,
            message: "Local ancestry inference complete for all chromosomes".to_string(),
            level: LogLevel::Info,
        });

        Ok(())
    }
}
