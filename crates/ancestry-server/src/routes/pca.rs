use axum::extract::{Query, State};
use axum::routing::get;
use axum::{Json, Router};
use serde::Deserialize;
use serde_json::{json, Value};

use crate::state::AppState;

#[derive(Debug, Deserialize)]
pub struct PcaQuery {
    pub components: Option<String>,
}

pub fn routes() -> Router<AppState> {
    Router::new().route("/pca", get(get_pca))
}

/// GET /api/pca?components=1,2 - Return PCA coordinates from real analysis.
async fn get_pca(
    State(state): State<AppState>,
    Query(query): Query<PcaQuery>,
) -> Json<Value> {
    let components_str = query.components.unwrap_or_else(|| "1,2".to_string());
    let components: Vec<usize> = components_str
        .split(',')
        .filter_map(|s| s.trim().parse().ok())
        .collect();

    let pc_x = components.first().copied().unwrap_or(1);
    let pc_y = components.get(1).copied().unwrap_or(2);

    // Load real PCA data from results
    let pca_path = state.results_dir.join("pca_data.json");
    if let Ok(data) = tokio::fs::read_to_string(&pca_path).await {
        if let Ok(pca_json) = serde_json::from_str::<Value>(&data) {
            // pca_data.json has: { points: [...], varianceExplained: [...] }
            let points = pca_json.get("points").cloned().unwrap_or(json!([]));
            let var_explained = pca_json
                .get("varianceExplained")
                .cloned()
                .unwrap_or(json!([]));

            // Transform points to include selected PC axes
            let samples: Vec<Value> = points
                .as_array()
                .unwrap_or(&vec![])
                .iter()
                .filter_map(|p| {
                    let coords = p.get("coordinates")?.as_array()?;
                    let x = coords.get(pc_x.saturating_sub(1))?.as_f64()?;
                    let y = coords.get(pc_y.saturating_sub(1))?.as_f64()?;
                    Some(json!({
                        "id": p.get("sampleId")?,
                        "population": p.get("population")?,
                        "x": x,
                        "y": y,
                        "coordinates": coords,
                    }))
                })
                .collect();

            let var_arr = var_explained.as_array();
            let var_x = var_arr
                .and_then(|a| a.get(pc_x.saturating_sub(1)))
                .and_then(|v| v.as_f64())
                .unwrap_or(0.0);
            let var_y = var_arr
                .and_then(|a| a.get(pc_y.saturating_sub(1)))
                .and_then(|v| v.as_f64())
                .unwrap_or(0.0);

            return Json(json!({
                "pc_x": pc_x,
                "pc_y": pc_y,
                "variance_explained": var_explained,
                "var_x": var_x,
                "var_y": var_y,
                "samples": samples,
                "total": samples.len(),
            }));
        }
    }

    // Fallback if no data file exists
    Json(json!({
        "pc_x": pc_x,
        "pc_y": pc_y,
        "variance_explained": [],
        "samples": [],
        "total": 0,
        "error": "PCA results not yet available. Run the pipeline first."
    }))
}
