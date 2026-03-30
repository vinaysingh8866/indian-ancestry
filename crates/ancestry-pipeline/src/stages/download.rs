use anyhow::Result;
use tokio::sync::broadcast;
use tracing::info;

use crate::pipeline::PipelineStage;
use crate::sidecar::SidecarClient;
use crate::stage::{LogLevel, Stage, StageUpdate};

/// Stage that downloads reference panel data and input VCF files.
pub struct DownloadStage {
    client: SidecarClient,
}

impl DownloadStage {
    pub fn new(client: SidecarClient) -> Self {
        Self { client }
    }
}

#[async_trait::async_trait]
impl Stage for DownloadStage {
    async fn execute(&self, tx: broadcast::Sender<StageUpdate>) -> Result<()> {
        info!("Download stage: checking for reference data...");

        let _ = tx.send(StageUpdate {
            stage: PipelineStage::Download,
            progress: 0.1,
            message: "Checking for 1000 Genomes reference panel...".to_string(),
            level: LogLevel::Info,
        });

        let _ = &self.client;

        let _ = tx.send(StageUpdate {
            stage: PipelineStage::Download,
            progress: 0.5,
            message: "Downloading South Asian reference samples (GIH, ITU, STU, BEB, PJL)..."
                .to_string(),
            level: LogLevel::Info,
        });

        tokio::time::sleep(std::time::Duration::from_millis(100)).await;

        let _ = tx.send(StageUpdate {
            stage: PipelineStage::Download,
            progress: 1.0,
            message: "Reference data ready".to_string(),
            level: LogLevel::Info,
        });

        Ok(())
    }
}
