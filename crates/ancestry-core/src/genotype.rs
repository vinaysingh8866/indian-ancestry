use ndarray::Array2;
use serde::{Deserialize, Serialize};

/// A matrix of genotype calls: rows = samples, columns = SNPs.
/// Values: 0 = homozygous ref, 1 = heterozygous, 2 = homozygous alt, 255 = missing.
#[derive(Debug, Clone)]
pub struct GenotypeMatrix {
    /// The underlying matrix (samples x snps).
    pub data: Array2<u8>,
    /// Number of samples (rows).
    pub n_samples: usize,
    /// Number of SNPs (columns).
    pub n_snps: usize,
}

/// Information about a single SNP.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SnpInfo {
    pub chromosome: String,
    pub position: u64,
    pub ref_allele: String,
    pub alt_allele: String,
    pub id: String,
}

/// Information about a single sample.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SampleInfo {
    pub id: String,
    pub population: Option<String>,
    pub region: Option<String>,
}

impl GenotypeMatrix {
    /// Create a new GenotypeMatrix from an ndarray Array2.
    pub fn new(data: Array2<u8>) -> Self {
        let n_samples = data.nrows();
        let n_snps = data.ncols();
        Self {
            data,
            n_samples,
            n_snps,
        }
    }

    /// Create an empty GenotypeMatrix with the given dimensions.
    pub fn zeros(n_samples: usize, n_snps: usize) -> Self {
        Self {
            data: Array2::zeros((n_samples, n_snps)),
            n_samples,
            n_snps,
        }
    }

    /// Get the genotype for a specific sample and SNP.
    pub fn get(&self, sample: usize, snp: usize) -> u8 {
        self.data[[sample, snp]]
    }

    /// Set the genotype for a specific sample and SNP.
    pub fn set(&mut self, sample: usize, snp: usize, value: u8) {
        self.data[[sample, snp]] = value;
    }

    /// Compute allele frequencies for each SNP across all samples.
    /// Returns a vector of alternate allele frequencies.
    pub fn allele_frequencies(&self) -> Vec<f64> {
        let mut freqs = Vec::with_capacity(self.n_snps);
        for snp_idx in 0..self.n_snps {
            let col = self.data.column(snp_idx);
            let mut alt_count = 0u64;
            let mut total_alleles = 0u64;
            for &g in col.iter() {
                if g != 255 {
                    alt_count += g as u64;
                    total_alleles += 2;
                }
            }
            if total_alleles > 0 {
                freqs.push(alt_count as f64 / total_alleles as f64);
            } else {
                freqs.push(0.0);
            }
        }
        freqs
    }

    /// Compute allele frequencies for a subset of samples (by index).
    pub fn allele_frequencies_for_samples(&self, sample_indices: &[usize]) -> Vec<f64> {
        let mut freqs = Vec::with_capacity(self.n_snps);
        for snp_idx in 0..self.n_snps {
            let mut alt_count = 0u64;
            let mut total_alleles = 0u64;
            for &si in sample_indices {
                let g = self.data[[si, snp_idx]];
                if g != 255 {
                    alt_count += g as u64;
                    total_alleles += 2;
                }
            }
            if total_alleles > 0 {
                freqs.push(alt_count as f64 / total_alleles as f64);
            } else {
                freqs.push(0.0);
            }
        }
        freqs
    }

    /// Convert the genotype matrix to a floating-point matrix, replacing missing
    /// values (255) with the column mean (mean imputation).
    pub fn to_f64_imputed(&self) -> Array2<f64> {
        let freqs = self.allele_frequencies();
        let mut result = Array2::zeros((self.n_samples, self.n_snps));
        for i in 0..self.n_samples {
            for j in 0..self.n_snps {
                let g = self.data[[i, j]];
                if g == 255 {
                    result[[i, j]] = 2.0 * freqs[j]; // mean imputation
                } else {
                    result[[i, j]] = g as f64;
                }
            }
        }
        result
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use ndarray::array;

    #[test]
    fn test_allele_frequencies() {
        let data = array![[0u8, 1, 2], [1, 1, 0], [2, 0, 1], [0, 2, 1]];
        let gm = GenotypeMatrix::new(data);
        let freqs = gm.allele_frequencies();
        // SNP 0: (0+1+2+0)/8 = 0.375
        // SNP 1: (1+1+0+2)/8 = 0.5
        // SNP 2: (2+0+1+1)/8 = 0.5
        assert!((freqs[0] - 0.375).abs() < 1e-10);
        assert!((freqs[1] - 0.5).abs() < 1e-10);
        assert!((freqs[2] - 0.5).abs() < 1e-10);
    }
}
