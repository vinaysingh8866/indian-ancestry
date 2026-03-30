use serde::{Deserialize, Serialize};

/// Ancestry state for a genomic segment.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub enum Ancestry {
    /// Steppe pastoralist component (Yamnaya/Sintashta-related).
    Steppe,
    /// Ancient Ancestral South Indian component (indigenous hunter-gatherer).
    Aasi,
    /// Indus Valley Civilization / Iranian farmer-related component.
    Ivc,
    /// Unknown or ambiguous ancestry.
    Unknown,
}

impl Ancestry {
    /// Convert from a state index (as used in the HMM).
    pub fn from_state(state: usize) -> Self {
        match state {
            0 => Ancestry::Steppe,
            1 => Ancestry::Aasi,
            2 => Ancestry::Ivc,
            _ => Ancestry::Unknown,
        }
    }

    /// Convert to a state index.
    pub fn to_state(self) -> usize {
        match self {
            Ancestry::Steppe => 0,
            Ancestry::Aasi => 1,
            Ancestry::Ivc => 2,
            Ancestry::Unknown => 3,
        }
    }

    /// Human-readable label.
    pub fn label(&self) -> &'static str {
        match self {
            Ancestry::Steppe => "Steppe",
            Ancestry::Aasi => "AASI",
            Ancestry::Ivc => "IVC",
            Ancestry::Unknown => "Unknown",
        }
    }
}

/// A contiguous segment of a single ancestry along a chromosome.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct AncestrySegment {
    /// Chromosome number (1-22 for autosomes).
    pub chromosome: u8,
    /// Start position in base pairs (inclusive).
    pub start_bp: u64,
    /// End position in base pairs (inclusive).
    pub end_bp: u64,
    /// Inferred ancestry for this segment.
    pub ancestry: Ancestry,
    /// Confidence score (0.0 to 1.0), typically from forward-backward posteriors.
    pub confidence: f64,
    /// Number of SNPs in this segment.
    pub snp_count: usize,
}

impl AncestrySegment {
    /// Length of this segment in base pairs.
    pub fn length_bp(&self) -> u64 {
        if self.end_bp >= self.start_bp {
            self.end_bp - self.start_bp + 1
        } else {
            0
        }
    }

    /// Length in megabases.
    pub fn length_mb(&self) -> f64 {
        self.length_bp() as f64 / 1_000_000.0
    }
}

/// The full chromosome painting for a single sample.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ChromosomePainting {
    /// Sample identifier.
    pub sample_id: String,
    /// All ancestry segments across all chromosomes, sorted by chromosome and position.
    pub segments: Vec<AncestrySegment>,
}

impl ChromosomePainting {
    /// Create a new empty painting for a sample.
    pub fn new(sample_id: String) -> Self {
        Self {
            sample_id,
            segments: Vec::new(),
        }
    }

    /// Get segments for a specific chromosome.
    pub fn segments_for_chr(&self, chr: u8) -> Vec<&AncestrySegment> {
        self.segments
            .iter()
            .filter(|s| s.chromosome == chr)
            .collect()
    }

    /// Compute the genome-wide proportion of a given ancestry.
    pub fn ancestry_proportion(&self, ancestry: Ancestry) -> f64 {
        let total_bp: u64 = self.segments.iter().map(|s| s.length_bp()).sum();
        if total_bp == 0 {
            return 0.0;
        }
        let ancestry_bp: u64 = self
            .segments
            .iter()
            .filter(|s| s.ancestry == ancestry)
            .map(|s| s.length_bp())
            .sum();
        ancestry_bp as f64 / total_bp as f64
    }

    /// Merge adjacent segments with the same ancestry.
    ///
    /// This is useful for simplifying the painting for visualization at lower resolutions.
    pub fn merge_adjacent(&mut self) {
        if self.segments.len() <= 1 {
            return;
        }

        // Sort by chromosome and start position
        self.segments
            .sort_by(|a, b| a.chromosome.cmp(&b.chromosome).then(a.start_bp.cmp(&b.start_bp)));

        let mut merged: Vec<AncestrySegment> = Vec::new();

        for seg in self.segments.drain(..) {
            if let Some(last) = merged.last_mut() {
                if last.chromosome == seg.chromosome && last.ancestry == seg.ancestry {
                    // Merge: extend the last segment
                    last.end_bp = seg.end_bp;
                    // Weighted average confidence (save old count before incrementing)
                    let old_count = last.snp_count as f64;
                    let new_count = seg.snp_count as f64;
                    last.snp_count += seg.snp_count;
                    let total = old_count + new_count;
                    last.confidence =
                        (last.confidence * old_count + seg.confidence * new_count) / total;
                    continue;
                }
            }
            merged.push(seg);
        }

        self.segments = merged;
    }

    /// Aggregate segments for visualization at a given resolution (in base pairs per pixel).
    /// Segments smaller than `min_bp` are merged with their neighbors.
    pub fn aggregate_for_resolution(&self, min_bp: u64) -> Vec<AncestrySegment> {
        let mut result = self.segments.clone();

        // Merge segments that are too small
        let mut merged = Vec::new();
        for seg in result.drain(..) {
            if let Some(last) = merged.last_mut() {
                let last_seg: &mut AncestrySegment = last;
                if last_seg.chromosome == seg.chromosome && seg.length_bp() < min_bp {
                    // Absorb small segment into the previous one
                    last_seg.end_bp = seg.end_bp;
                    last_seg.snp_count += seg.snp_count;
                    continue;
                }
            }
            merged.push(seg);
        }

        merged
    }

    /// Count the number of ancestry switches on a given chromosome.
    pub fn count_switches(&self, chr: u8) -> usize {
        let chr_segs = self.segments_for_chr(chr);
        if chr_segs.len() <= 1 {
            return 0;
        }
        chr_segs
            .windows(2)
            .filter(|w| w[0].ancestry != w[1].ancestry)
            .count()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_ancestry_proportion() {
        let painting = ChromosomePainting {
            sample_id: "test".to_string(),
            segments: vec![
                AncestrySegment {
                    chromosome: 1,
                    start_bp: 0,
                    end_bp: 999,
                    ancestry: Ancestry::Steppe,
                    confidence: 0.95,
                    snp_count: 100,
                },
                AncestrySegment {
                    chromosome: 1,
                    start_bp: 1000,
                    end_bp: 1999,
                    ancestry: Ancestry::Aasi,
                    confidence: 0.90,
                    snp_count: 100,
                },
            ],
        };

        let steppe_prop = painting.ancestry_proportion(Ancestry::Steppe);
        assert!((steppe_prop - 0.5).abs() < 1e-6);
    }

    #[test]
    fn test_segment_length() {
        let seg = AncestrySegment {
            chromosome: 1,
            start_bp: 1000,
            end_bp: 2000,
            ancestry: Ancestry::Steppe,
            confidence: 0.9,
            snp_count: 50,
        };
        assert_eq!(seg.length_bp(), 1001);
        assert!((seg.length_mb() - 0.001001).abs() < 1e-6);
    }

    #[test]
    fn test_merge_adjacent_two_segments() {
        let mut painting = ChromosomePainting {
            sample_id: "test".to_string(),
            segments: vec![
                AncestrySegment {
                    chromosome: 1,
                    start_bp: 0,
                    end_bp: 999,
                    ancestry: Ancestry::Steppe,
                    confidence: 0.8,
                    snp_count: 100,
                },
                AncestrySegment {
                    chromosome: 1,
                    start_bp: 1000,
                    end_bp: 1999,
                    ancestry: Ancestry::Steppe,
                    confidence: 0.9,
                    snp_count: 100,
                },
            ],
        };

        painting.merge_adjacent();

        assert_eq!(painting.segments.len(), 1);
        let seg = &painting.segments[0];
        assert_eq!(seg.start_bp, 0);
        assert_eq!(seg.end_bp, 1999);
        assert_eq!(seg.snp_count, 200);
        assert!((seg.confidence - 0.85).abs() < 1e-6, "Expected 0.85, got {}", seg.confidence);
    }

    #[test]
    fn test_merge_adjacent_three_segments() {
        let mut painting = ChromosomePainting {
            sample_id: "test".to_string(),
            segments: vec![
                AncestrySegment {
                    chromosome: 1,
                    start_bp: 0,
                    end_bp: 999,
                    ancestry: Ancestry::Steppe,
                    confidence: 0.8,
                    snp_count: 100,
                },
                AncestrySegment {
                    chromosome: 1,
                    start_bp: 1000,
                    end_bp: 1999,
                    ancestry: Ancestry::Steppe,
                    confidence: 0.9,
                    snp_count: 100,
                },
                AncestrySegment {
                    chromosome: 1,
                    start_bp: 2000,
                    end_bp: 2999,
                    ancestry: Ancestry::Steppe,
                    confidence: 0.7,
                    snp_count: 100,
                },
            ],
        };

        painting.merge_adjacent();

        assert_eq!(painting.segments.len(), 1);
        let seg = &painting.segments[0];
        assert_eq!(seg.snp_count, 300);
        // Weighted average: (0.8*100 + 0.9*100 + 0.7*100) / 300 = 240/300 = 0.8
        assert!((seg.confidence - 0.8).abs() < 1e-6, "Expected 0.8, got {}", seg.confidence);
    }

    #[test]
    fn test_merge_different_ancestry_not_merged() {
        let mut painting = ChromosomePainting {
            sample_id: "test".to_string(),
            segments: vec![
                AncestrySegment {
                    chromosome: 1,
                    start_bp: 0,
                    end_bp: 999,
                    ancestry: Ancestry::Steppe,
                    confidence: 0.9,
                    snp_count: 100,
                },
                AncestrySegment {
                    chromosome: 1,
                    start_bp: 1000,
                    end_bp: 1999,
                    ancestry: Ancestry::Aasi,
                    confidence: 0.85,
                    snp_count: 100,
                },
            ],
        };

        painting.merge_adjacent();
        assert_eq!(painting.segments.len(), 2);
    }

    #[test]
    fn test_count_switches() {
        let painting = ChromosomePainting {
            sample_id: "test".to_string(),
            segments: vec![
                AncestrySegment { chromosome: 1, start_bp: 0, end_bp: 999, ancestry: Ancestry::Steppe, confidence: 0.9, snp_count: 100 },
                AncestrySegment { chromosome: 1, start_bp: 1000, end_bp: 1999, ancestry: Ancestry::Aasi, confidence: 0.9, snp_count: 100 },
                AncestrySegment { chromosome: 1, start_bp: 2000, end_bp: 2999, ancestry: Ancestry::Steppe, confidence: 0.9, snp_count: 100 },
            ],
        };
        assert_eq!(painting.count_switches(1), 2);
        assert_eq!(painting.count_switches(2), 0);
    }
}
