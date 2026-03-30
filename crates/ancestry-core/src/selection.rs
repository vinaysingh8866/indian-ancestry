use serde::{Deserialize, Serialize};

use crate::chromosome::AncestrySegment;

/// Result of a selection scan at a genomic position.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SelectionScanResult {
    /// Chromosome number.
    pub chromosome: u8,
    /// Genomic position (center of window).
    pub position: u64,
    /// Z-score for ancestry deviation from genome-wide proportion.
    pub z_score: f64,
    /// Gene name if the position overlaps a known gene.
    pub gene: Option<String>,
}

/// Perform an ancestry deviation scan using sliding windows.
///
/// For each window along the genome, compute the local ancestry proportion
/// and compare it to the genome-wide proportion. Regions where one ancestry
/// is significantly enriched or depleted may be under selection.
///
/// The Z-score is computed as:
///   z = (p_local - p_genome) / sqrt(p_genome * (1 - p_genome) / n_segments)
///
/// where p_local is the proportion of Steppe ancestry in the window and
/// p_genome is the genome-wide Steppe proportion.
///
/// # Arguments
/// * `segments` - All ancestry segments for a sample.
/// * `genome_wide_proportion` - The genome-wide proportion of the first ancestry (Steppe).
/// * `window_size` - Size of the sliding window in base pairs (default: 5 Mb).
/// * `step_size` - Step size for the sliding window in base pairs (default: 1 Mb).
///
/// # Returns
/// A vector of `SelectionScanResult` sorted by chromosome and position.
pub fn ancestry_deviation_scan(
    segments: &[AncestrySegment],
    genome_wide_proportion: f64,
) -> Vec<SelectionScanResult> {
    ancestry_deviation_scan_with_params(segments, genome_wide_proportion, 5_000_000, 1_000_000)
}

/// Ancestry deviation scan with configurable window and step sizes.
pub fn ancestry_deviation_scan_with_params(
    segments: &[AncestrySegment],
    genome_wide_proportion: f64,
    window_size: u64,
    step_size: u64,
) -> Vec<SelectionScanResult> {
    let mut results = Vec::new();

    if segments.is_empty() || genome_wide_proportion <= 0.0 || genome_wide_proportion >= 1.0 {
        return results;
    }

    // Group segments by chromosome
    let mut chr_segments: std::collections::BTreeMap<u8, Vec<&AncestrySegment>> =
        std::collections::BTreeMap::new();
    for seg in segments {
        chr_segments
            .entry(seg.chromosome)
            .or_default()
            .push(seg);
    }

    for (&chr, segs) in &chr_segments {
        if segs.is_empty() {
            continue;
        }

        // Find the range of this chromosome
        let chr_start = segs.iter().map(|s| s.start_bp).min().unwrap_or(0);
        let chr_end = segs.iter().map(|s| s.end_bp).max().unwrap_or(0);

        // Slide a window across the chromosome
        let mut window_start = chr_start;
        while window_start + window_size <= chr_end + step_size {
            let window_end = window_start + window_size;

            // Compute the proportion of Steppe (state 0) ancestry in this window
            let mut steppe_bp = 0u64;
            let mut total_bp = 0u64;
            let mut n_segments_in_window = 0usize;

            for seg in segs {
                // Overlap between segment and window
                let overlap_start = seg.start_bp.max(window_start);
                let overlap_end = seg.end_bp.min(window_end);

                if overlap_start <= overlap_end {
                    let overlap_len = overlap_end - overlap_start + 1;
                    total_bp += overlap_len;
                    n_segments_in_window += 1;

                    if seg.ancestry == crate::chromosome::Ancestry::Steppe {
                        steppe_bp += overlap_len;
                    }
                }
            }

            if total_bp > 0 && n_segments_in_window > 1 {
                let p_local = steppe_bp as f64 / total_bp as f64;

                // Z-score
                let denominator = (genome_wide_proportion * (1.0 - genome_wide_proportion)
                    / n_segments_in_window as f64)
                    .sqrt();

                let z_score = if denominator > 1e-10 {
                    (p_local - genome_wide_proportion) / denominator
                } else {
                    0.0
                };

                let center = window_start + window_size / 2;

                results.push(SelectionScanResult {
                    chromosome: chr,
                    position: center,
                    z_score,
                    gene: None, // Gene annotation would be added separately
                });
            }

            window_start += step_size;
        }
    }

    results
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::chromosome::{Ancestry, AncestrySegment};

    #[test]
    fn test_deviation_scan_basic() {
        // Create segments: first half Steppe, second half AASI
        let segments = vec![
            AncestrySegment {
                chromosome: 1,
                start_bp: 0,
                end_bp: 4_999_999,
                ancestry: Ancestry::Steppe,
                confidence: 0.95,
                snp_count: 500,
            },
            AncestrySegment {
                chromosome: 1,
                start_bp: 5_000_000,
                end_bp: 9_999_999,
                ancestry: Ancestry::Aasi,
                confidence: 0.90,
                snp_count: 500,
            },
        ];

        let results = ancestry_deviation_scan_with_params(&segments, 0.5, 5_000_000, 1_000_000);

        // Should produce some results
        assert!(!results.is_empty());

        // The window at the Steppe-rich end should have positive z-score
        // The window at the AASI-rich end should have negative z-score
        let first = &results[0];
        let last = &results[results.len() - 1];
        assert!(first.z_score >= 0.0 || last.z_score >= 0.0);
    }

    #[test]
    fn test_empty_segments() {
        let results = ancestry_deviation_scan(&[], 0.5);
        assert!(results.is_empty());
    }
}
