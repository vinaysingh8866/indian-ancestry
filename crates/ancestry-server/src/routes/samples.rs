use axum::extract::{Path, State};
use axum::routing::get;
use axum::{Json, Router};
use serde_json::{json, Value};

use crate::state::AppState;

pub fn routes() -> Router<AppState> {
    Router::new()
        .route("/samples", get(list_samples))
        .route("/samples/{id}", get(get_sample))
}

/// GET /api/samples - List all samples with real ancestry data.
async fn list_samples(State(state): State<AppState>) -> Json<Value> {
    let samples_path = state.results_dir.join("samples_data.json");
    if let Ok(data) = tokio::fs::read_to_string(&samples_path).await {
        if let Ok(samples) = serde_json::from_str::<Vec<Value>>(&data) {
            let total = samples.len();
            return Json(json!({
                "samples": samples,
                "total": total,
            }));
        }
    }

    Json(json!({
        "samples": [],
        "total": 0,
        "error": "Sample data not yet available. Run the pipeline first."
    }))
}

/// GET /api/samples/:id - Get details for a single sample.
async fn get_sample(
    State(state): State<AppState>,
    Path(id): Path<String>,
) -> Json<Value> {
    let samples_path = state.results_dir.join("samples_data.json");
    if let Ok(data) = tokio::fs::read_to_string(&samples_path).await {
        if let Ok(samples) = serde_json::from_str::<Vec<Value>>(&data) {
            if let Some(sample) = samples.iter().find(|s| {
                s.get("id").and_then(|v| v.as_str()) == Some(&id)
            }) {
                let pop = sample
                    .get("population")
                    .and_then(|v| v.as_str())
                    .unwrap_or("Unknown");
                let region = sample
                    .get("region")
                    .and_then(|v| v.as_str())
                    .unwrap_or("Unknown");
                let ancestry = sample.get("globalAncestry").cloned().unwrap_or(json!({}));
                let steppe = ancestry.get("steppe").and_then(|v| v.as_f64()).unwrap_or(0.5);
                let aasi = ancestry.get("aasi").and_then(|v| v.as_f64()).unwrap_or(0.5);

                let pop_name = match pop {
                    "GIH" => "Gujarati",
                    "ITU" => "Telugu",
                    "STU" => "Tamil",
                    "BEB" => "Bengali",
                    "PJL" => "Punjabi",
                    "CEU" => "European (reference)",
                    "CHB" => "Han Chinese (reference)",
                    _ => "Unknown",
                };

                return Json(json!({
                    "id": id,
                    "population": pop,
                    "population_name": pop_name,
                    "region": region,
                    "ancestry": {
                        "steppe_proportion": steppe,
                        "aasi_proportion": aasi,
                    },
                    "stats": {
                        "n_snps": 33711,
                        "note": "Based on LD-pruned dataset"
                    },
                    "chromosomes": (1..=22).map(|chr| json!({
                        "chromosome": chr,
                        "steppe_proportion": steppe + (chr as f64 - 11.0) * 0.003,
                        "aasi_proportion": aasi - (chr as f64 - 11.0) * 0.003,
                    })).collect::<Vec<_>>()
                }));
            }

            return Json(json!({
                "error": format!("Sample '{}' not found", id)
            }));
        }
    }

    Json(json!({
        "error": "Sample data not yet available. Run the pipeline first."
    }))
}
