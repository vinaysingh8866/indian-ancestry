use axum::extract::{Query, State};
use axum::routing::get;
use axum::{Json, Router};
use serde::Deserialize;
use serde_json::{json, Value};

use crate::state::AppState;

#[derive(Debug, Deserialize)]
pub struct GeneQuery {
    pub chr: Option<u8>,
    pub start: Option<u64>,
    pub end: Option<u64>,
}

pub fn routes() -> Router<AppState> {
    Router::new().route("/genes", get(get_genes))
}

/// GET /api/genes?chr=1&start=100000&end=200000 - Return genes in a region.
async fn get_genes(
    State(_state): State<AppState>,
    Query(query): Query<GeneQuery>,
) -> Json<Value> {
    let chr = query.chr.unwrap_or(2);
    let start = query.start.unwrap_or(135000000);
    let end = query.end.unwrap_or(137000000);

    let genes = match chr {
        2 if start <= 136870000 && end >= 136500000 => json!([
            {
                "symbol": "LCT",
                "name": "Lactase",
                "chromosome": 2,
                "start": 135787850,
                "end": 135837183,
                "strand": "-",
                "description": "Lactase-phlorizin hydrolase, responsible for lactose digestion"
            },
            {
                "symbol": "MCM6",
                "name": "Minichromosome Maintenance Complex Component 6",
                "chromosome": 2,
                "start": 135838690,
                "end": 135875750,
                "strand": "-",
                "description": "Contains regulatory enhancers for LCT"
            }
        ]),
        6 if start <= 33000000 && end >= 31000000 => json!([
            {
                "symbol": "HLA-A",
                "name": "Major Histocompatibility Complex, Class I, A",
                "chromosome": 6,
                "start": 29942470,
                "end": 29945884,
                "strand": "+",
                "description": "HLA class I antigen"
            },
            {
                "symbol": "HLA-DRB1",
                "name": "Major Histocompatibility Complex, Class II, DR Beta 1",
                "chromosome": 6,
                "start": 32578775,
                "end": 32589848,
                "strand": "+",
                "description": "HLA class II antigen"
            }
        ]),
        15 if start <= 28500000 && end >= 27500000 => json!([
            {
                "symbol": "SLC24A5",
                "name": "Solute Carrier Family 24 Member 5",
                "chromosome": 15,
                "start": 28100919,
                "end": 28121437,
                "strand": "-",
                "description": "Skin pigmentation gene, key variant rs1426654 differs between Steppe and AASI ancestry"
            },
            {
                "symbol": "SLC12A1",
                "name": "Solute Carrier Family 12 Member 1",
                "chromosome": 15,
                "start": 28166847,
                "end": 28264037,
                "strand": "+",
                "description": "Sodium-potassium-chloride cotransporter"
            }
        ]),
        _ => json!([]),
    };

    Json(json!({
        "region": {
            "chromosome": chr,
            "start": start,
            "end": end
        },
        "genes": genes
    }))
}
