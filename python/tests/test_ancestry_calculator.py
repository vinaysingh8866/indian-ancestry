"""Tests for ancestry_calculator module."""

import numpy as np
import pytest

from sidecar.tools.ancestry_calculator import (
    estimate_ancestry,
    _compute_standard_errors,
    _find_closest_population,
)


QPADM_PROPS = {
    'PJL':     (0.387, 0.310, 0.303),
    'Kalash':  (0.438, 0.459, 0.103),
    'Balochi': (0.609, 0.379, 0.012),
}


def _make_synthetic_data(n_snps=5000, true_ivc=0.4, true_steppe=0.3, true_aasi=0.3, seed=42):
    """Generate synthetic source freqs and dosages for a sample with known ancestry."""
    rng = np.random.RandomState(seed)

    # Generate source allele frequencies
    source_freqs = rng.uniform(0.05, 0.95, (n_snps, 3))
    # Make sources somewhat differentiated
    source_freqs[:, 0] *= rng.uniform(0.5, 1.5, n_snps)  # IVC
    source_freqs[:, 1] *= rng.uniform(0.5, 1.5, n_snps)  # Steppe
    source_freqs[:, 2] *= rng.uniform(0.5, 1.5, n_snps)  # AASI
    source_freqs = np.clip(source_freqs, 0.01, 0.99)

    # Mixed frequency for this individual
    p = true_ivc * source_freqs[:, 0] + true_steppe * source_freqs[:, 1] + true_aasi * source_freqs[:, 2]
    p = np.clip(p, 0.01, 0.99)

    # Sample genotypes: binomial(2, p)
    dosages = rng.binomial(2, p)
    matched_indices = list(range(n_snps))

    return dosages.tolist(), matched_indices, source_freqs


class TestEstimateAncestry:
    def test_known_ancestry_recovery(self):
        """With enough SNPs, MLE should recover the true ancestry proportions."""
        dosages, indices, source_freqs = _make_synthetic_data(
            n_snps=10000, true_ivc=0.4, true_steppe=0.35, true_aasi=0.25
        )
        result = estimate_ancestry(dosages, indices, source_freqs, qpadm_props=QPADM_PROPS)

        assert abs(result['ivc'] - 0.4) < 0.1
        assert abs(result['steppe'] - 0.35) < 0.1
        assert abs(result['aasi'] - 0.25) < 0.1

    def test_proportions_sum_to_one(self):
        dosages, indices, source_freqs = _make_synthetic_data()
        result = estimate_ancestry(dosages, indices, source_freqs)

        total = result['ivc'] + result['steppe'] + result['aasi']
        assert abs(total - 1.0) < 1e-6

    def test_proportions_non_negative(self):
        dosages, indices, source_freqs = _make_synthetic_data()
        result = estimate_ancestry(dosages, indices, source_freqs)

        assert result['ivc'] >= 0
        assert result['steppe'] >= 0
        assert result['aasi'] >= 0

    def test_standard_errors_non_negative(self):
        dosages, indices, source_freqs = _make_synthetic_data()
        result = estimate_ancestry(dosages, indices, source_freqs)

        assert result['std_errors']['ivc'] >= 0
        assert result['std_errors']['steppe'] >= 0
        assert result['std_errors']['aasi'] >= 0

    def test_n_snps_reported(self):
        dosages, indices, source_freqs = _make_synthetic_data(n_snps=5000)
        result = estimate_ancestry(dosages, indices, source_freqs)

        assert result['n_snps_used'] > 0
        assert result['n_snps_matched'] == 5000

    def test_high_steppe_sample(self):
        """A sample with 80% Steppe should be estimated near that."""
        dosages, indices, source_freqs = _make_synthetic_data(
            n_snps=8000, true_ivc=0.1, true_steppe=0.8, true_aasi=0.1
        )
        result = estimate_ancestry(dosages, indices, source_freqs)
        assert result['steppe'] > 0.5  # Should be clearly Steppe-dominant


class TestFindClosestPopulation:
    def test_finds_correct_match(self):
        closest = _find_closest_population(0.4, 0.45, 0.15, QPADM_PROPS)
        assert closest == 'Kalash'  # (0.438, 0.459, 0.103)

    def test_returns_none_without_props(self):
        assert _find_closest_population(0.5, 0.3, 0.2, None) is None
        assert _find_closest_population(0.5, 0.3, 0.2, {}) is None


class TestComputeStandardErrors:
    def test_returns_non_negative(self):
        # Simple quadratic: (x-0.4)^2 + (y-0.3)^2
        def neg_ll(params):
            return (params[0] - 0.4) ** 2 + (params[1] - 0.3) ** 2

        x_opt = np.array([0.4, 0.3])
        se_ivc, se_steppe, se_aasi = _compute_standard_errors(neg_ll, x_opt, 1000)
        assert se_ivc >= 0
        assert se_steppe >= 0
        assert se_aasi >= 0
