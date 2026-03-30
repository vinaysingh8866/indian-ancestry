use std::collections::HashMap;

use axum::extract::{Query, State};
use axum::routing::get;
use axum::{Json, Router};
use serde::Deserialize;
use serde_json::{json, Value};

use crate::state::AppState;

#[derive(Debug, Deserialize)]
pub struct CompareQuery {
    pub pops: Option<String>,
}

const POPULATION_NAMES: &[(&str, &str, &str)] = &[
    ("GIH", "Gujarati", "Gujarat, Western India"),
    ("ITU", "Telugu", "Andhra Pradesh / Telangana"),
    ("STU", "Tamil", "Tamil Nadu / Sri Lanka"),
    ("BEB", "Bengali", "Bengal / Bangladesh"),
    ("PJL", "Punjabi", "Punjab"),
    ("CEU", "European (reference)", "Northern Europe"),
    ("CHB", "Han Chinese (reference)", "Beijing, China"),
];

pub fn routes() -> Router<AppState> {
    Router::new()
        .route("/populations", get(list_populations))
        .route("/populations/compare", get(compare_populations))
}

/// Load samples and compute per-population statistics.
async fn load_population_stats(state: &AppState) -> Option<HashMap<String, PopStats>> {
    let samples_path = state.results_dir.join("samples_data.json");
    let data = tokio::fs::read_to_string(&samples_path).await.ok()?;
    let samples: Vec<Value> = serde_json::from_str(&data).ok()?;

    let mut stats: HashMap<String, PopStats> = HashMap::new();
    for s in &samples {
        let pop = match s.get("population").and_then(|v| v.as_str()) {
            Some(p) => p.to_string(),
            None => continue,
        };
        let ancestry = match s.get("globalAncestry") {
            Some(a) => a,
            None => continue,
        };
        let steppe = match ancestry.get("steppe").and_then(|v| v.as_f64()) {
            Some(v) => v,
            None => continue,
        };
        let aasi = match ancestry.get("aasi").and_then(|v| v.as_f64()) {
            Some(v) => v,
            None => continue,
        };

        let entry = stats.entry(pop).or_insert_with(PopStats::default);
        entry.count += 1;
        entry.steppe_sum += steppe;
        entry.aasi_sum += aasi;
        entry.steppe_values.push(steppe);
    }
    Some(stats)
}

#[derive(Default)]
struct PopStats {
    count: usize,
    steppe_sum: f64,
    aasi_sum: f64,
    steppe_values: Vec<f64>,
}

impl PopStats {
    fn mean_steppe(&self) -> f64 {
        if self.count == 0 {
            0.0
        } else {
            self.steppe_sum / self.count as f64
        }
    }
    fn mean_aasi(&self) -> f64 {
        if self.count == 0 {
            0.0
        } else {
            self.aasi_sum / self.count as f64
        }
    }
    fn std_steppe(&self) -> f64 {
        if self.count < 2 {
            return 0.0;
        }
        let mean = self.mean_steppe();
        let var: f64 = self
            .steppe_values
            .iter()
            .map(|v| (v - mean).powi(2))
            .sum::<f64>()
            / (self.count - 1) as f64;
        var.sqrt()
    }
}

/// GET /api/populations - List all populations with real statistics.
async fn list_populations(State(state): State<AppState>) -> Json<Value> {
    if let Some(stats) = load_population_stats(&state).await {
        let populations: Vec<Value> = POPULATION_NAMES
            .iter()
            .filter_map(|(code, name, region)| {
                let s = stats.get(*code)?;
                Some(json!({
                    "code": code,
                    "name": name,
                    "region": region,
                    "n_samples": s.count,
                    "mean_steppe": (s.mean_steppe() * 1000.0).round() / 1000.0,
                    "mean_aasi": (s.mean_aasi() * 1000.0).round() / 1000.0,
                    "std_steppe": (s.std_steppe() * 1000.0).round() / 1000.0,
                }))
            })
            .collect();

        return Json(json!({ "populations": populations }));
    }

    Json(json!({
        "populations": [],
        "error": "Population data not yet available. Run the pipeline first."
    }))
}

/// GET /api/populations/compare?pops=GIH,STU - Compare two populations.
async fn compare_populations(
    State(state): State<AppState>,
    Query(query): Query<CompareQuery>,
) -> Json<Value> {
    let pops_str = query.pops.unwrap_or_else(|| "GIH,STU".to_string());
    let pops: Vec<&str> = pops_str.split(',').map(|s| s.trim()).collect();

    let pop1 = pops.first().copied().unwrap_or("GIH");
    let pop2 = pops.get(1).copied().unwrap_or("STU");

    if let Some(stats) = load_population_stats(&state).await {
        let s1 = stats.get(pop1);
        let s2 = stats.get(pop2);

        if let (Some(s1), Some(s2)) = (s1, s2) {
            let steppe_diff = (s1.mean_steppe() - s2.mean_steppe()).abs();
            return Json(json!({
                "population_1": pop1,
                "population_2": pop2,
                "pop1_n_samples": s1.count,
                "pop2_n_samples": s2.count,
                "ancestry_comparison": {
                    "pop1_mean_steppe": (s1.mean_steppe() * 1000.0).round() / 1000.0,
                    "pop1_mean_aasi": (s1.mean_aasi() * 1000.0).round() / 1000.0,
                    "pop1_std_steppe": (s1.std_steppe() * 1000.0).round() / 1000.0,
                    "pop2_mean_steppe": (s2.mean_steppe() * 1000.0).round() / 1000.0,
                    "pop2_mean_aasi": (s2.mean_aasi() * 1000.0).round() / 1000.0,
                    "pop2_std_steppe": (s2.std_steppe() * 1000.0).round() / 1000.0,
                    "steppe_difference": (steppe_diff * 1000.0).round() / 1000.0,
                },
            }));
        }
    }

    Json(json!({
        "population_1": pop1,
        "population_2": pop2,
        "error": "Population data not available."
    }))
}
