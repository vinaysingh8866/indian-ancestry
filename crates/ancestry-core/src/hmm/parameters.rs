use ndarray::Array2;
use serde::{Deserialize, Serialize};

/// Parameters for the ancestry HMM.
///
/// The model assumes `n_states` ancestry populations (e.g., 2 for Steppe/AASI, 3 for Steppe/IVC/AASI).
/// Transition probabilities between adjacent SNPs depend on genetic distance
/// and generations since admixture, following the Li & Stephens framework.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct HmmParameters {
    /// Number of ancestry states (e.g., 2 for Steppe/AASI, 3 for Steppe/IVC/AASI).
    pub n_states: usize,

    /// Initial state probabilities (length = n_states), should sum to 1.
    pub initial_probs: Vec<f64>,

    /// Emission probabilities: shape (n_states, n_snps).
    /// emission_probs[[state, snp]] = P(observed allele | ancestry state).
    /// Typically derived from reference population allele frequencies.
    pub emission_probs: Array2<f64>,

    /// Genetic distances between adjacent SNPs in Morgans.
    /// Length = n_snps - 1.
    pub genetic_distances: Vec<f64>,

    /// Generations since admixture event. Controls how quickly
    /// transitions between ancestry states occur.
    pub generations_since_admixture: f64,
}

impl HmmParameters {
    /// Compute the transition matrix between two adjacent SNPs.
    ///
    /// Uses a continuous-time Markov model parameterized by the genetic distance
    /// and generations since admixture:
    ///
    ///   P(switch from state i to state j) = (1 - e^{-g * d}) * pi_j   for i != j
    ///   P(stay in state i)                 = e^{-g * d} + (1 - e^{-g * d}) * pi_i
    ///
    /// where:
    ///   g = generations_since_admixture
    ///   d = genetic distance in Morgans between the two SNPs
    ///   pi_j = initial (equilibrium) probability of state j
    ///
    /// Returns an n_states x n_states transition matrix.
    pub fn transition_matrix(&self, snp_gap_index: usize) -> Array2<f64> {
        let d = self.genetic_distances[snp_gap_index];
        let g = self.generations_since_admixture;

        let recomb = 1.0 - (-g * d).exp();
        let stay = (-g * d).exp();

        let mut trans = Array2::zeros((self.n_states, self.n_states));

        for i in 0..self.n_states {
            for j in 0..self.n_states {
                if i == j {
                    trans[[i, j]] = stay + recomb * self.initial_probs[j];
                } else {
                    trans[[i, j]] = recomb * self.initial_probs[j];
                }
            }
        }

        trans
    }

    /// Compute the log of the transition matrix for numerical stability.
    pub fn log_transition_matrix(&self, snp_gap_index: usize) -> Array2<f64> {
        let trans = self.transition_matrix(snp_gap_index);
        trans.mapv(|v| if v > 0.0 { v.ln() } else { f64::NEG_INFINITY })
    }

    /// Get the log emission probability for a given observation at a given SNP and state.
    ///
    /// The observation is a genotype dosage (0, 1, or 2 copies of the alt allele).
    /// We model emissions using a binomial:
    ///   P(obs=k | state, snp) = C(2,k) * p^k * (1-p)^(2-k)
    /// where p = emission_probs[[state, snp]] is the alt allele freq in the reference pop.
    pub fn log_emission(&self, state: usize, snp: usize, observation: u8) -> f64 {
        let p = self.emission_probs[[state, snp]].clamp(1e-10, 1.0 - 1e-10);
        let k = observation as f64;
        let n = 2.0;

        // log C(2, k) + k * log(p) + (2-k) * log(1-p)
        let log_binom_coeff = match observation {
            0 => 0.0,                   // C(2,0) = 1
            1 => std::f64::consts::LN_2, // C(2,1) = 2, ln(2)
            2 => 0.0,                   // C(2,2) = 1
            _ => return f64::NEG_INFINITY, // missing or invalid
        };

        log_binom_coeff + k * p.ln() + (n - k) * (1.0 - p).ln()
    }

    /// Validate that the parameters are consistent.
    pub fn validate(&self) -> Result<(), String> {
        if self.initial_probs.len() != self.n_states {
            return Err(format!(
                "initial_probs length {} != n_states {}",
                self.initial_probs.len(),
                self.n_states
            ));
        }

        let sum: f64 = self.initial_probs.iter().sum();
        if (sum - 1.0).abs() > 1e-6 {
            return Err(format!("initial_probs sum to {} instead of 1.0", sum));
        }

        if self.emission_probs.nrows() != self.n_states {
            return Err(format!(
                "emission_probs rows {} != n_states {}",
                self.emission_probs.nrows(),
                self.n_states
            ));
        }

        let n_snps = self.emission_probs.ncols();
        if n_snps == 0 {
            return Err("emission_probs has 0 columns (no SNPs)".to_string());
        }

        if self.genetic_distances.len() != n_snps - 1 {
            return Err(format!(
                "genetic_distances length {} != n_snps - 1 = {}",
                self.genetic_distances.len(),
                n_snps - 1
            ));
        }

        if self.generations_since_admixture <= 0.0 {
            return Err("generations_since_admixture must be positive".to_string());
        }

        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use ndarray::array;

    #[test]
    fn test_transition_matrix_sums_to_one() {
        let params = HmmParameters {
            n_states: 2,
            initial_probs: vec![0.6, 0.4],
            emission_probs: Array2::zeros((2, 3)),
            genetic_distances: vec![0.01, 0.02],
            generations_since_admixture: 50.0,
        };

        let trans = params.transition_matrix(0);
        for i in 0..2 {
            let row_sum: f64 = trans.row(i).sum();
            assert!(
                (row_sum - 1.0).abs() < 1e-10,
                "Row {} sums to {}",
                i,
                row_sum
            );
        }
    }

    #[test]
    fn test_zero_distance_means_no_switch() {
        let params = HmmParameters {
            n_states: 2,
            initial_probs: vec![0.5, 0.5],
            emission_probs: Array2::zeros((2, 2)),
            genetic_distances: vec![0.0],
            generations_since_admixture: 100.0,
        };

        let trans = params.transition_matrix(0);
        // With zero distance, the transition matrix should be identity
        assert!((trans[[0, 0]] - 1.0).abs() < 1e-10);
        assert!((trans[[0, 1]] - 0.0).abs() < 1e-10);
        assert!((trans[[1, 0]] - 0.0).abs() < 1e-10);
        assert!((trans[[1, 1]] - 1.0).abs() < 1e-10);
    }

    #[test]
    fn test_emission_probabilities() {
        let params = HmmParameters {
            n_states: 2,
            initial_probs: vec![0.5, 0.5],
            emission_probs: array![[0.1, 0.9], [0.8, 0.2]],
            genetic_distances: vec![0.01],
            generations_since_admixture: 50.0,
        };

        // For state 0, snp 0 with p=0.1:
        // P(obs=0) = (1-0.1)^2 = 0.81
        let log_p = params.log_emission(0, 0, 0);
        assert!((log_p - 0.81_f64.ln()).abs() < 1e-6);

        // P(obs=1) = 2 * 0.1 * 0.9 = 0.18
        let log_p = params.log_emission(0, 0, 1);
        assert!((log_p - 0.18_f64.ln()).abs() < 1e-6);
    }
}
