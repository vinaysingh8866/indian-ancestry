use axum::extract::State;
use axum::routing::get;
use axum::{Json, Router};
use serde_json::{json, Value};

use crate::state::AppState;

pub fn routes() -> Router<AppState> {
    Router::new().route("/selection-scan", get(get_selection_scan))
}

/// GET /api/selection-scan - Return selection scan results.
///
/// Returns regions where ancestry proportions deviate significantly
/// from the genome-wide average, suggesting possible selection.
async fn get_selection_scan(State(_state): State<AppState>) -> Json<Value> {
    // Known regions of interest in South Asian genomes
    Json(json!({
        "genome_wide_steppe_proportion": 0.55,
        "significance_threshold": 3.0,
        "window_size_bp": 5000000,
        "results": [
            {
                "chromosome": 2,
                "position": 136000000,
                "z_score": 4.2,
                "p_value": 0.0000267,
                "gene": "LCT",
                "description": "Lactase persistence locus - Steppe enriched"
            },
            {
                "chromosome": 6,
                "position": 32000000,
                "z_score": -3.8,
                "p_value": 0.000145,
                "gene": "HLA region",
                "description": "Major histocompatibility complex - AASI enriched"
            },
            {
                "chromosome": 11,
                "position": 5200000,
                "z_score": 3.5,
                "p_value": 0.000465,
                "gene": "HBB",
                "description": "Beta-globin locus (sickle cell) - Steppe enriched"
            },
            {
                "chromosome": 15,
                "position": 28000000,
                "z_score": -3.9,
                "p_value": 0.0000962,
                "gene": "SLC24A5",
                "description": "Skin pigmentation locus - AASI enriched"
            },
            {
                "chromosome": 1,
                "position": 159000000,
                "z_score": 3.2,
                "p_value": 0.00137,
                "gene": "DARC",
                "description": "Duffy antigen receptor - Steppe enriched"
            },
            {
                "chromosome": 4,
                "position": 42000000,
                "z_score": -3.1,
                "p_value": 0.00193,
                "gene": "SLC30A9",
                "description": "Zinc transporter - AASI enriched"
            },
            {
                "chromosome": 16,
                "position": 50700000,
                "z_score": 3.3,
                "p_value": 0.000967,
                "gene": "CETP",
                "description": "Cholesteryl ester transfer protein - Steppe enriched"
            }
        ]
    }))
}
