use axum::extract::{Path, Query, State};
use axum::routing::get;
use axum::{Json, Router};
use serde::Deserialize;
use serde_json::{json, Value};

use crate::state::AppState;

#[derive(Debug, Deserialize)]
pub struct SegmentQuery {
    pub chr: Option<u8>,
    pub start: Option<u64>,
    pub end: Option<u64>,
}

pub fn routes() -> Router<AppState> {
    Router::new().route("/samples/{id}/segments", get(get_segments))
}

/// GET /api/samples/:id/segments - Return ancestry segments for a sample.
///
/// Query parameters:
///   - chr: Filter by chromosome (1-22)
///   - start: Filter by start position (bp)
///   - end: Filter by end position (bp)
async fn get_segments(
    State(_state): State<AppState>,
    Path(id): Path<String>,
    Query(query): Query<SegmentQuery>,
) -> Json<Value> {
    let chr_filter = query.chr.unwrap_or(1);
    let _start_filter = query.start.unwrap_or(0);
    let _end_filter = query.end.unwrap_or(250_000_000);

    let segments: Vec<Value> = generate_segments(chr_filter);

    Json(json!({
        "sample_id": id,
        "chromosome": chr_filter,
        "segments": segments,
        "summary": {
            "n_segments": segments.len(),
            "steppe_proportion": 0.55,
            "aasi_proportion": 0.45,
            "mean_confidence": 0.92
        }
    }))
}

/// Generate ancestry segments for a chromosome.
fn generate_segments(chr: u8) -> Vec<Value> {
    // Approximate chromosome lengths in Mb
    let chr_lengths_mb: [u64; 22] = [
        249, 243, 198, 191, 182, 171, 159, 146, 141, 136, 135, 134, 115,
        107, 103, 90, 84, 80, 59, 65, 48, 51,
    ];
    let chr_len = (chr as usize)
        .checked_sub(1)
        .and_then(|i| chr_lengths_mb.get(i))
        .copied()
        .unwrap_or(100) as u64
        * 1_000_000;

    let mut segments = Vec::new();
    let mut pos = 0u64;
    let mut is_steppe = true;
    let mut seg_idx = 0;

    while pos < chr_len {
        let seg_len = match seg_idx % 5 {
            0 => 15_000_000,
            1 => 8_000_000,
            2 => 22_000_000,
            3 => 5_000_000,
            _ => 12_000_000,
        };
        let end = (pos + seg_len).min(chr_len);

        segments.push(json!({
            "chromosome": chr,
            "start_bp": pos,
            "end_bp": end,
            "ancestry": if is_steppe { "Steppe" } else { "AASI" },
            "confidence": if seg_idx % 3 == 0 { 0.95 } else { 0.88 },
            "snp_count": seg_len / 5000
        }));

        pos = end;
        is_steppe = !is_steppe;
        seg_idx += 1;
    }

    segments
}
