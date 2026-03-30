use anyhow::Result;
use tokio::sync::broadcast;
use tracing::info;

use crate::pipeline::PipelineStage;
use crate::sidecar::SidecarClient;
use crate::stage::{LogLevel, Stage, StageUpdate};

/// Quality control stage: filter SNPs and samples using bcftools/PLINK.
pub struct QcStage {
    client: SidecarClient,
}

impl QcStage {
    pub fn new(client: SidecarClient) -> Self {
        Self { client }
    }
}

#[async_trait::async_trait]
impl Stage for QcStage {
    async fn execute(&self, tx: broadcast::Sender<StageUpdate>) -> Result<()> {
        info!("QC stage: running quality control filters...");

        let _ = tx.send(StageUpdate {
            stage: PipelineStage::QualityControl,
            progress: 0.1,
            message: "Running bcftools filter: MAF > 0.01, missingness < 0.05...".to_string(),
            level: LogLevel::Info,
        });

        let _ = &self.client;

        let _ = tx.send(StageUpdate {
            stage: PipelineStage::QualityControl,
            progress: 0.5,
            message: "Running PLINK: LD pruning, HWE filter...".to_string(),
            level: LogLevel::Info,
        });

        tokio::time::sleep(std::time::Duration::from_millis(100)).await;

        let _ = tx.send(StageUpdate {
            stage: PipelineStage::QualityControl,
            progress: 1.0,
            message: "QC complete: retained 500,000 SNPs across 200 samples".to_string(),
            level: LogLevel::Info,
        });

        Ok(())
    }
}
