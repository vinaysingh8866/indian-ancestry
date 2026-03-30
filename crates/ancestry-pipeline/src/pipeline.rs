use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex};

use chrono::{DateTime, Utc};
use serde::{Deserialize, Serialize};
use tokio::sync::broadcast;
use tracing::{error, info};

use crate::sidecar::SidecarClient;
use crate::stage::{Stage, StageUpdate};
use crate::stages;

/// Overall pipeline state.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum PipelineState {
    Idle,
    Running,
    Completed,
    Failed,
}

/// Individual pipeline stages.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum PipelineStage {
    Download,
    QualityControl,
    Phasing,
    GlobalAncestry,
    LocalAncestry,
    Analysis,
}

impl PipelineStage {
    /// Return all stages in execution order.
    pub fn all_stages() -> Vec<Self> {
        vec![
            PipelineStage::Download,
            PipelineStage::QualityControl,
            PipelineStage::Phasing,
            PipelineStage::GlobalAncestry,
            PipelineStage::LocalAncestry,
            PipelineStage::Analysis,
        ]
    }

    /// Human-readable name.
    pub fn display_name(&self) -> &'static str {
        match self {
            PipelineStage::Download => "Download Reference Data",
            PipelineStage::QualityControl => "Quality Control",
            PipelineStage::Phasing => "Phasing",
            PipelineStage::GlobalAncestry => "Global Ancestry (ADMIXTURE)",
            PipelineStage::LocalAncestry => "Local Ancestry (RFMix)",
            PipelineStage::Analysis => "Analysis & Visualization",
        }
    }
}

/// State of an individual stage.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum StageState {
    Pending,
    Running,
    Completed,
    Failed,
    Skipped,
}

/// Status of a single pipeline stage.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct StageStatus {
    pub stage: PipelineStage,
    pub state: StageState,
    pub progress: f32,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub started_at: Option<DateTime<Utc>>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub completed_at: Option<DateTime<Utc>>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub error: Option<String>,
}

/// Shared mutable state between the Pipeline struct and spawned tasks.
#[derive(Debug)]
struct SharedState {
    pipeline_state: PipelineState,
    stages: Vec<StageStatus>,
}

/// The main pipeline orchestrator.
pub struct Pipeline {
    shared: Arc<Mutex<SharedState>>,
    pub tx: broadcast::Sender<StageUpdate>,
    stop_flag: Arc<AtomicBool>,
    sidecar_url: String,
}

impl Pipeline {
    /// Create a new pipeline with default configuration.
    pub fn new() -> Self {
        let (tx, _rx) = broadcast::channel(256);

        let stages = PipelineStage::all_stages()
            .into_iter()
            .map(|stage| StageStatus {
                stage,
                state: StageState::Pending,
                progress: 0.0,
                started_at: None,
                completed_at: None,
                error: None,
            })
            .collect();

        Self {
            shared: Arc::new(Mutex::new(SharedState {
                pipeline_state: PipelineState::Idle,
                stages,
            })),
            tx,
            stop_flag: Arc::new(AtomicBool::new(false)),
            sidecar_url: "http://localhost:8001".to_string(),
        }
    }

    /// Create a new pipeline with a custom sidecar URL.
    pub fn with_sidecar_url(mut self, url: String) -> Self {
        self.sidecar_url = url;
        self
    }

    /// Subscribe to pipeline updates.
    pub fn subscribe(&self) -> broadcast::Receiver<StageUpdate> {
        self.tx.subscribe()
    }

    /// Start the pipeline. Returns a JoinHandle for the pipeline task.
    /// Returns None if the pipeline is already running.
    pub fn start(&mut self) -> Option<tokio::task::JoinHandle<()>> {
        // Double-start guard
        {
            let state = self.shared.lock().unwrap();
            if state.pipeline_state == PipelineState::Running {
                return None;
            }
        }

        self.stop_flag.store(false, Ordering::SeqCst);

        // Reset all stages and set to Running
        {
            let mut state = self.shared.lock().unwrap();
            state.pipeline_state = PipelineState::Running;
            for status in &mut state.stages {
                status.state = StageState::Pending;
                status.progress = 0.0;
                status.started_at = None;
                status.completed_at = None;
                status.error = None;
            }
        }

        let tx = self.tx.clone();
        let stop_flag = self.stop_flag.clone();
        let sidecar_url = self.sidecar_url.clone();
        let shared = self.shared.clone();

        Some(tokio::spawn(async move {
            let client = SidecarClient::new(&sidecar_url);

            let stage_impls: Vec<Box<dyn Stage + Send + Sync>> = vec![
                Box::new(stages::download::DownloadStage::new(client.clone())),
                Box::new(stages::qc::QcStage::new(client.clone())),
                Box::new(stages::phase::PhaseStage::new(client.clone())),
                Box::new(stages::global_ancestry::GlobalAncestryStage::new(
                    client.clone(),
                )),
                Box::new(stages::local_ancestry::LocalAncestryStage::new(
                    client.clone(),
                )),
                Box::new(stages::analysis::AnalysisStage::new(client)),
            ];

            for (i, stage_impl) in stage_impls.iter().enumerate() {
                // Check stop flag
                if stop_flag.load(Ordering::SeqCst) {
                    info!("Pipeline stopped by user");
                    if let Ok(mut state) = shared.lock() {
                        state.pipeline_state = PipelineState::Idle;
                    }
                    let _ = tx.send(StageUpdate {
                        stage: PipelineStage::all_stages()[i],
                        progress: 0.0,
                        message: "Pipeline stopped by user".to_string(),
                        level: crate::stage::LogLevel::Warn,
                    });
                    return;
                }

                let stage_type = PipelineStage::all_stages()[i];
                info!("Starting stage: {}", stage_type.display_name());

                // Update shared state: mark stage as Running
                if let Ok(mut state) = shared.lock() {
                    if let Some(ss) = state.stages.get_mut(i) {
                        ss.state = StageState::Running;
                        ss.started_at = Some(Utc::now());
                    }
                }

                let _ = tx.send(StageUpdate {
                    stage: stage_type,
                    progress: 0.0,
                    message: format!("Starting {}", stage_type.display_name()),
                    level: crate::stage::LogLevel::Info,
                });

                match stage_impl.execute(tx.clone()).await {
                    Ok(()) => {
                        info!("Stage completed: {}", stage_type.display_name());
                        if let Ok(mut state) = shared.lock() {
                            if let Some(ss) = state.stages.get_mut(i) {
                                ss.state = StageState::Completed;
                                ss.progress = 1.0;
                                ss.completed_at = Some(Utc::now());
                            }
                        }
                        let _ = tx.send(StageUpdate {
                            stage: stage_type,
                            progress: 1.0,
                            message: format!("Completed {}", stage_type.display_name()),
                            level: crate::stage::LogLevel::Info,
                        });
                    }
                    Err(e) => {
                        error!("Stage failed: {} - {}", stage_type.display_name(), e);
                        if let Ok(mut state) = shared.lock() {
                            if let Some(ss) = state.stages.get_mut(i) {
                                ss.state = StageState::Failed;
                                ss.error = Some(format!("{}", e));
                                ss.completed_at = Some(Utc::now());
                            }
                            state.pipeline_state = PipelineState::Failed;
                        }
                        let _ = tx.send(StageUpdate {
                            stage: stage_type,
                            progress: 0.0,
                            message: format!("Failed: {}", e),
                            level: crate::stage::LogLevel::Error,
                        });
                        return;
                    }
                }
            }

            info!("Pipeline completed successfully");
            if let Ok(mut state) = shared.lock() {
                state.pipeline_state = PipelineState::Completed;
            }
        }))
    }

    /// Stop the pipeline.
    pub fn stop(&mut self) {
        self.stop_flag.store(true, Ordering::SeqCst);
        if let Ok(mut state) = self.shared.lock() {
            state.pipeline_state = PipelineState::Idle;
        }
    }

    /// Get the current status of all stages.
    pub fn get_status(&self) -> (PipelineState, Vec<StageStatus>) {
        let state = self.shared.lock().unwrap();
        (state.pipeline_state, state.stages.clone())
    }
}

impl Default for Pipeline {
    fn default() -> Self {
        Self::new()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_pipeline_initial_state() {
        let pipeline = Pipeline::new();
        let (state, stages) = pipeline.get_status();
        assert_eq!(state, PipelineState::Idle);
        assert_eq!(stages.len(), 6);
        for s in &stages {
            assert_eq!(s.state, StageState::Pending);
            assert_eq!(s.progress, 0.0);
        }
    }

    #[test]
    fn test_pipeline_stage_order() {
        let stages = PipelineStage::all_stages();
        assert_eq!(stages.len(), 6);
        assert_eq!(stages[0], PipelineStage::Download);
        assert_eq!(stages[1], PipelineStage::QualityControl);
        assert_eq!(stages[2], PipelineStage::Phasing);
        assert_eq!(stages[3], PipelineStage::GlobalAncestry);
        assert_eq!(stages[4], PipelineStage::LocalAncestry);
        assert_eq!(stages[5], PipelineStage::Analysis);
    }
}
