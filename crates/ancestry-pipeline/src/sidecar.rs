use anyhow::{Context, Result};
use serde::{Deserialize, Serialize};

/// Client for communicating with the Python sidecar process.
///
/// The Python sidecar wraps bioinformatics tools (bcftools, PLINK, ADMIXTURE,
/// Eagle2, RFMix2) and exposes them via HTTP endpoints.
#[derive(Debug, Clone)]
pub struct SidecarClient {
    client: reqwest::Client,
    base_url: String,
}

/// Generic response from the sidecar.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SidecarResponse {
    pub success: bool,
    pub message: String,
    #[serde(default)]
    pub output_path: Option<String>,
    #[serde(default)]
    pub exit_code: Option<i32>,
}

/// Parameters for a bcftools command.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct BcftoolsParams {
    pub input_vcf: String,
    pub output_vcf: String,
    pub filters: Vec<String>,
}

/// Parameters for a PLINK command.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct PlinkParams {
    pub input_prefix: String,
    pub output_prefix: String,
    pub operations: Vec<String>,
}

/// Parameters for ADMIXTURE.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct AdmixtureParams {
    pub input_bed: String,
    pub k: usize,
    pub supervised: bool,
    pub threads: usize,
}

/// Parameters for Eagle2 phasing.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct EagleParams {
    pub input_vcf: String,
    pub output_vcf: String,
    pub genetic_map: String,
    pub reference_panel: Option<String>,
    pub chromosome: Option<u8>,
}

/// Parameters for RFMix2.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct RfmixParams {
    pub query_vcf: String,
    pub reference_vcf: String,
    pub sample_map: String,
    pub genetic_map: String,
    pub output_prefix: String,
    pub chromosome: u8,
    pub generations: f64,
}

impl SidecarClient {
    /// Create a new sidecar client with the given base URL.
    pub fn new(base_url: &str) -> Self {
        Self {
            client: reqwest::Client::new(),
            base_url: base_url.trim_end_matches('/').to_string(),
        }
    }

    /// Check if the sidecar is running and healthy.
    pub async fn health_check(&self) -> Result<bool> {
        let url = format!("{}/health", self.base_url);
        let resp = self
            .client
            .get(&url)
            .send()
            .await
            .context("Failed to reach sidecar health endpoint")?;
        Ok(resp.status().is_success())
    }

    /// Run a bcftools command via the sidecar.
    pub async fn run_bcftools(&self, params: &BcftoolsParams) -> Result<SidecarResponse> {
        let url = format!("{}/tools/bcftools", self.base_url);
        let resp = self
            .client
            .post(&url)
            .json(params)
            .send()
            .await
            .context("Failed to call bcftools endpoint")?
            .json::<SidecarResponse>()
            .await
            .context("Failed to parse bcftools response")?;
        Ok(resp)
    }

    /// Run a PLINK command via the sidecar.
    pub async fn run_plink(&self, params: &PlinkParams) -> Result<SidecarResponse> {
        let url = format!("{}/tools/plink", self.base_url);
        let resp = self
            .client
            .post(&url)
            .json(params)
            .send()
            .await
            .context("Failed to call PLINK endpoint")?
            .json::<SidecarResponse>()
            .await
            .context("Failed to parse PLINK response")?;
        Ok(resp)
    }

    /// Run ADMIXTURE via the sidecar.
    pub async fn run_admixture(&self, params: &AdmixtureParams) -> Result<SidecarResponse> {
        let url = format!("{}/tools/admixture", self.base_url);
        let resp = self
            .client
            .post(&url)
            .json(params)
            .send()
            .await
            .context("Failed to call ADMIXTURE endpoint")?
            .json::<SidecarResponse>()
            .await
            .context("Failed to parse ADMIXTURE response")?;
        Ok(resp)
    }

    /// Run Eagle2 phasing via the sidecar.
    pub async fn run_eagle(&self, params: &EagleParams) -> Result<SidecarResponse> {
        let url = format!("{}/tools/eagle", self.base_url);
        let resp = self
            .client
            .post(&url)
            .json(params)
            .send()
            .await
            .context("Failed to call Eagle endpoint")?
            .json::<SidecarResponse>()
            .await
            .context("Failed to parse Eagle response")?;
        Ok(resp)
    }

    /// Run RFMix2 via the sidecar.
    pub async fn run_rfmix(&self, params: &RfmixParams) -> Result<SidecarResponse> {
        let url = format!("{}/tools/rfmix", self.base_url);
        let resp = self
            .client
            .post(&url)
            .json(params)
            .send()
            .await
            .context("Failed to call RFMix endpoint")?
            .json::<SidecarResponse>()
            .await
            .context("Failed to parse RFMix response")?;
        Ok(resp)
    }
}
