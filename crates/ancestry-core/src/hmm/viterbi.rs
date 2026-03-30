use ndarray::Array2;

use super::parameters::HmmParameters;

/// Run the Viterbi algorithm to find the most likely ancestry state sequence.
///
/// All computations are performed in log-space to avoid numerical underflow.
///
/// # Arguments
/// * `observations` - Genotype dosages (0, 1, 2) for each SNP position.
/// * `params` - HMM parameters including emission probs, transition model, etc.
///
/// # Returns
/// A vector of state indices (one per SNP) representing the most likely path.
pub fn viterbi(observations: &[u8], params: &HmmParameters) -> Vec<usize> {
    let n_snps = observations.len();
    let n_states = params.n_states;

    if n_snps == 0 {
        return Vec::new();
    }

    // V[t][s] = log probability of the most likely path ending in state s at time t
    let mut v = Array2::<f64>::from_elem((n_snps, n_states), f64::NEG_INFINITY);

    // Backpointer matrix for traceback
    let mut backpointer = Array2::<usize>::zeros((n_snps, n_states));

    // --- Initialization (t = 0) ---
    for s in 0..n_states {
        let log_init = if params.initial_probs[s] > 0.0 {
            params.initial_probs[s].ln()
        } else {
            f64::NEG_INFINITY
        };
        let log_emit = params.log_emission(s, 0, observations[0]);
        v[[0, s]] = log_init + log_emit;
    }

    // --- Recursion (t = 1..n_snps-1) ---
    for t in 1..n_snps {
        let log_trans = params.log_transition_matrix(t - 1);

        for s in 0..n_states {
            let log_emit = params.log_emission(s, t, observations[t]);

            let mut best_log_prob = f64::NEG_INFINITY;
            let mut best_prev_state = 0;

            for prev_s in 0..n_states {
                let candidate = v[[t - 1, prev_s]] + log_trans[[prev_s, s]];
                if candidate > best_log_prob {
                    best_log_prob = candidate;
                    best_prev_state = prev_s;
                }
            }

            v[[t, s]] = best_log_prob + log_emit;
            backpointer[[t, s]] = best_prev_state;
        }
    }

    // --- Termination: find the best final state ---
    let mut best_final_state = 0;
    let mut best_final_prob = f64::NEG_INFINITY;
    for s in 0..n_states {
        if v[[n_snps - 1, s]] > best_final_prob {
            best_final_prob = v[[n_snps - 1, s]];
            best_final_state = s;
        }
    }

    // --- Traceback ---
    let mut path = vec![0usize; n_snps];
    path[n_snps - 1] = best_final_state;
    for t in (1..n_snps).rev() {
        path[t - 1] = backpointer[[t, path[t]]];
    }

    path
}

#[cfg(test)]
mod tests {
    use super::*;
    use ndarray::array;

    #[test]
    fn test_viterbi_simple() {
        // Two-state model: Steppe (state 0) and AASI (state 1)
        // Steppe has high freq of ref (low alt freq), AASI has high alt freq
        let params = HmmParameters {
            n_states: 2,
            initial_probs: vec![0.5, 0.5],
            emission_probs: array![
                [0.1, 0.1, 0.1, 0.9, 0.9, 0.9],  // Steppe: low alt then high alt
                [0.9, 0.9, 0.9, 0.1, 0.1, 0.1],  // AASI: high alt then low alt
            ],
            genetic_distances: vec![0.001, 0.001, 0.01, 0.001, 0.001],
            generations_since_admixture: 50.0,
        };

        // Observations: first 3 SNPs look like state 1 (high alt), last 3 like state 0 (low alt)
        let obs = vec![2, 2, 2, 2, 2, 2];

        let path = viterbi(&obs, &params);
        assert_eq!(path.len(), 6);

        // First 3 should favor state 1 (AASI has p=0.9 for these SNPs)
        assert_eq!(path[0], 1);
        assert_eq!(path[1], 1);
        assert_eq!(path[2], 1);

        // Last 3 should favor state 0 (Steppe has p=0.9 for these SNPs)
        assert_eq!(path[3], 0);
        assert_eq!(path[4], 0);
        assert_eq!(path[5], 0);
    }

    #[test]
    fn test_viterbi_empty() {
        let params = HmmParameters {
            n_states: 2,
            initial_probs: vec![0.5, 0.5],
            emission_probs: Array2::zeros((2, 0)),
            genetic_distances: vec![],
            generations_since_admixture: 50.0,
        };
        let path = viterbi(&[], &params);
        assert!(path.is_empty());
    }

    #[test]
    fn test_viterbi_single_snp() {
        let params = HmmParameters {
            n_states: 2,
            initial_probs: vec![0.5, 0.5],
            emission_probs: array![[0.9], [0.1]],
            genetic_distances: vec![],
            generations_since_admixture: 50.0,
        };
        // Obs=2 (homozygous alt): state 0 has p=0.9 so P(obs=2|s0) = 0.9^2 = 0.81
        // state 1 has p=0.1 so P(obs=2|s1) = 0.1^2 = 0.01
        let path = viterbi(&[2], &params);
        assert_eq!(path, vec![0]);
    }
}
