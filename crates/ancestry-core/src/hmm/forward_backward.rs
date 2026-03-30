use ndarray::Array2;

use super::parameters::HmmParameters;

/// Run the forward-backward algorithm to compute posterior state probabilities.
///
/// All internal computations use log-space for numerical stability.
/// The result is converted back to probability space before returning.
///
/// # Arguments
/// * `observations` - Genotype dosages (0, 1, 2) for each SNP position.
/// * `params` - HMM parameters.
///
/// # Returns
/// An Array2<f64> of shape (n_snps, n_states) where entry [t, s] is the
/// posterior probability P(state_t = s | all observations).
pub fn forward_backward(observations: &[u8], params: &HmmParameters) -> Array2<f64> {
    let n_snps = observations.len();
    let n_states = params.n_states;

    if n_snps == 0 {
        return Array2::zeros((0, n_states));
    }

    // --- Forward pass (in log-space) ---
    let mut log_alpha = Array2::<f64>::from_elem((n_snps, n_states), f64::NEG_INFINITY);

    // Initialization
    for s in 0..n_states {
        let log_init = if params.initial_probs[s] > 0.0 {
            params.initial_probs[s].ln()
        } else {
            f64::NEG_INFINITY
        };
        let log_emit = params.log_emission(s, 0, observations[0]);
        log_alpha[[0, s]] = log_init + log_emit;
    }

    // Forward recursion
    for t in 1..n_snps {
        let log_trans = params.log_transition_matrix(t - 1);

        for s in 0..n_states {
            let log_emit = params.log_emission(s, t, observations[t]);

            // log_alpha[t, s] = log_emit + log_sum_exp over prev states
            let mut log_terms = Vec::with_capacity(n_states);
            for prev_s in 0..n_states {
                log_terms.push(log_alpha[[t - 1, prev_s]] + log_trans[[prev_s, s]]);
            }
            log_alpha[[t, s]] = log_sum_exp(&log_terms) + log_emit;
        }
    }

    // --- Backward pass (in log-space) ---
    let mut log_beta = Array2::<f64>::from_elem((n_snps, n_states), f64::NEG_INFINITY);

    // Initialization: log_beta[T-1, s] = log(1) = 0
    for s in 0..n_states {
        log_beta[[n_snps - 1, s]] = 0.0;
    }

    // Backward recursion
    for t in (0..n_snps - 1).rev() {
        let log_trans = params.log_transition_matrix(t);

        for s in 0..n_states {
            let mut log_terms = Vec::with_capacity(n_states);
            for next_s in 0..n_states {
                let log_emit = params.log_emission(next_s, t + 1, observations[t + 1]);
                log_terms.push(
                    log_trans[[s, next_s]] + log_emit + log_beta[[t + 1, next_s]],
                );
            }
            log_beta[[t, s]] = log_sum_exp(&log_terms);
        }
    }

    // --- Compute posteriors ---
    let mut posteriors = Array2::zeros((n_snps, n_states));

    for t in 0..n_snps {
        // log_gamma[t, s] = log_alpha[t, s] + log_beta[t, s]
        let mut log_gamma = Vec::with_capacity(n_states);
        for s in 0..n_states {
            log_gamma.push(log_alpha[[t, s]] + log_beta[[t, s]]);
        }

        // Normalize: subtract log_sum_exp to convert to probabilities
        let log_norm = log_sum_exp(&log_gamma);

        for s in 0..n_states {
            posteriors[[t, s]] = (log_gamma[s] - log_norm).exp();
        }
    }

    posteriors
}

/// Compute log(sum(exp(values))) in a numerically stable way.
///
/// Uses the log-sum-exp trick: log(sum(exp(x_i))) = max + log(sum(exp(x_i - max)))
fn log_sum_exp(values: &[f64]) -> f64 {
    if values.is_empty() {
        return f64::NEG_INFINITY;
    }

    let max_val = values
        .iter()
        .cloned()
        .fold(f64::NEG_INFINITY, f64::max);

    if max_val == f64::NEG_INFINITY {
        return f64::NEG_INFINITY;
    }

    let sum_exp: f64 = values.iter().map(|&v| (v - max_val).exp()).sum();

    max_val + sum_exp.ln()
}

#[cfg(test)]
mod tests {
    use super::*;
    use ndarray::array;

    #[test]
    fn test_log_sum_exp() {
        let vals = vec![1.0_f64.ln(), 2.0_f64.ln(), 3.0_f64.ln()];
        let result = log_sum_exp(&vals);
        // exp(result) should be 1 + 2 + 3 = 6
        assert!((result.exp() - 6.0).abs() < 1e-10);
    }

    #[test]
    fn test_posteriors_sum_to_one() {
        let params = HmmParameters {
            n_states: 2,
            initial_probs: vec![0.6, 0.4],
            emission_probs: array![[0.2, 0.3, 0.8], [0.8, 0.7, 0.2]],
            genetic_distances: vec![0.01, 0.02],
            generations_since_admixture: 50.0,
        };

        let obs = vec![1, 2, 0];
        let posteriors = forward_backward(&obs, &params);

        assert_eq!(posteriors.nrows(), 3);
        assert_eq!(posteriors.ncols(), 2);

        // Each row should sum to 1
        for t in 0..3 {
            let row_sum: f64 = posteriors.row(t).sum();
            assert!(
                (row_sum - 1.0).abs() < 1e-6,
                "Row {} sums to {}",
                t,
                row_sum
            );
        }
    }

    #[test]
    fn test_forward_backward_empty() {
        let params = HmmParameters {
            n_states: 2,
            initial_probs: vec![0.5, 0.5],
            emission_probs: Array2::zeros((2, 0)),
            genetic_distances: vec![],
            generations_since_admixture: 50.0,
        };
        let posteriors = forward_backward(&[], &params);
        assert_eq!(posteriors.nrows(), 0);
    }

    #[test]
    fn test_forward_backward_single_snp() {
        let params = HmmParameters {
            n_states: 2,
            initial_probs: vec![0.5, 0.5],
            emission_probs: array![[0.9], [0.1]],
            genetic_distances: vec![],
            generations_since_admixture: 50.0,
        };

        let posteriors = forward_backward(&[2], &params);
        assert_eq!(posteriors.nrows(), 1);
        // State 0 has p=0.9 => P(obs=2) = 0.81
        // State 1 has p=0.1 => P(obs=2) = 0.01
        // Posterior for state 0 = 0.5*0.81 / (0.5*0.81 + 0.5*0.01) = 0.81/0.82
        let expected_s0 = 0.81 / 0.82;
        assert!((posteriors[[0, 0]] - expected_s0).abs() < 1e-4);
    }
}
