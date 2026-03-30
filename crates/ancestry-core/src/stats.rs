/// Compute Weir and Cockerham's Fst between two populations.
///
/// Uses Hudson's estimator:
///   Fst = 1 - (Hw / Hb)
///
/// where Hw is the average within-population heterozygosity
/// and Hb is the between-population heterozygosity.
///
/// A simpler formulation based on allele frequencies:
///   Fst = (Ht - Hs) / Ht
///
/// where Ht = 2 * p_bar * (1 - p_bar) is the total heterozygosity
/// and Hs = (H1 + H2) / 2 is the mean within-population heterozygosity.
///
/// # Arguments
/// * `pop1_freqs` - Allele frequencies for population 1 (one per SNP).
/// * `pop2_freqs` - Allele frequencies for population 2 (one per SNP).
///
/// # Returns
/// Genome-wide Fst estimate (averaged across SNPs).
pub fn compute_fst(pop1_freqs: &[f64], pop2_freqs: &[f64]) -> f64 {
    assert_eq!(
        pop1_freqs.len(),
        pop2_freqs.len(),
        "Frequency vectors must have the same length"
    );

    let n = pop1_freqs.len();
    if n == 0 {
        return 0.0;
    }

    let mut numerator_sum = 0.0;
    let mut denominator_sum = 0.0;

    for i in 0..n {
        let p1 = pop1_freqs[i];
        let p2 = pop2_freqs[i];

        // Mean allele frequency
        let p_bar = (p1 + p2) / 2.0;

        // Total heterozygosity
        let ht = 2.0 * p_bar * (1.0 - p_bar);

        // Within-population heterozygosity
        let h1 = 2.0 * p1 * (1.0 - p1);
        let h2 = 2.0 * p2 * (1.0 - p2);
        let hs = (h1 + h2) / 2.0;

        numerator_sum += ht - hs;
        denominator_sum += ht;
    }

    if denominator_sum > 0.0 {
        (numerator_sum / denominator_sum).clamp(0.0, 1.0)
    } else {
        0.0
    }
}

/// Compute observed heterozygosity from a set of genotypes.
///
/// # Arguments
/// * `genotypes` - Genotype dosages (0, 1, 2; 255 = missing) for a set of samples at one SNP.
///
/// # Returns
/// The proportion of heterozygous individuals (genotype = 1).
pub fn compute_heterozygosity(genotypes: &[u8]) -> f64 {
    let mut het_count = 0u64;
    let mut total = 0u64;

    for &g in genotypes {
        if g != 255 {
            total += 1;
            if g == 1 {
                het_count += 1;
            }
        }
    }

    if total > 0 {
        het_count as f64 / total as f64
    } else {
        0.0
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_fst_identical_populations() {
        let freqs = vec![0.1, 0.5, 0.9];
        let fst = compute_fst(&freqs, &freqs);
        assert!((fst - 0.0).abs() < 1e-10, "Fst should be 0 for identical populations");
    }

    #[test]
    fn test_fst_divergent_populations() {
        // Completely fixed for different alleles
        let pop1 = vec![0.0, 0.0, 0.0];
        let pop2 = vec![1.0, 1.0, 1.0];
        let fst = compute_fst(&pop1, &pop2);
        assert!((fst - 1.0).abs() < 1e-10, "Fst should be 1 for fixed differences");
    }

    #[test]
    fn test_fst_moderate() {
        let pop1 = vec![0.1, 0.2, 0.3];
        let pop2 = vec![0.4, 0.5, 0.6];
        let fst = compute_fst(&pop1, &pop2);
        assert!(fst > 0.0 && fst < 1.0);
    }

    #[test]
    fn test_heterozygosity() {
        let genotypes = vec![0, 1, 1, 2, 0, 1, 255];
        let het = compute_heterozygosity(&genotypes);
        // 3 hets out of 6 non-missing
        assert!((het - 0.5).abs() < 1e-10);
    }

    #[test]
    fn test_heterozygosity_all_missing() {
        let genotypes = vec![255, 255, 255];
        let het = compute_heterozygosity(&genotypes);
        assert!((het - 0.0).abs() < 1e-10);
    }
}
