use axum::extract::{Query, State};
use axum::routing::get;
use axum::{Json, Router};
use serde::Deserialize;
use serde_json::{json, Value};

use crate::state::AppState;

#[derive(Debug, Deserialize)]
pub struct AdmixtureQuery {
    pub k: Option<usize>,
}

pub fn routes() -> Router<AppState> {
    Router::new().route("/admixture", get(get_admixture))
}

/// GET /api/admixture?k=3 - Return ADMIXTURE results from real analysis.
async fn get_admixture(
    State(state): State<AppState>,
    Query(query): Query<AdmixtureQuery>,
) -> Json<Value> {
    let k = query.k.unwrap_or(2);

    // Load real ADMIXTURE data from results
    let admix_path = state.results_dir.join("admixture_data.json");
    if let Ok(data) = tokio::fs::read_to_string(&admix_path).await {
        if let Ok(all_k) = serde_json::from_str::<Value>(&data) {
            // admixture_data.json has: { "2": [...], "3": [...], ... }
            let k_str = k.to_string();
            if let Some(samples) = all_k.get(&k_str) {
                let sample_arr = samples.as_array().cloned().unwrap_or_default();

                // Generate component labels
                let labels: Vec<String> = if k == 2 {
                    vec!["Component 1".into(), "Component 2".into()]
                } else {
                    (1..=k).map(|i| format!("Component {}", i)).collect()
                };

                return Json(json!({
                    "k": k,
                    "component_labels": labels,
                    "samples": sample_arr,
                    "total": sample_arr.len(),
                    "available_k": all_k.as_object()
                        .map(|o| o.keys().filter_map(|k| k.parse::<usize>().ok()).collect::<Vec<_>>())
                        .unwrap_or_default(),
                }));
            }

            // K value not available but we have data
            let available: Vec<usize> = all_k
                .as_object()
                .map(|o| {
                    o.keys()
                        .filter_map(|k| k.parse::<usize>().ok())
                        .collect()
                })
                .unwrap_or_default();

            return Json(json!({
                "k": k,
                "component_labels": [],
                "samples": [],
                "total": 0,
                "available_k": available,
                "error": format!("K={} not available. Available: {:?}", k, available),
            }));
        }
    }

    Json(json!({
        "k": k,
        "component_labels": [],
        "samples": [],
        "total": 0,
        "available_k": [],
        "error": "ADMIXTURE results not yet available. Run the pipeline first."
    }))
}
