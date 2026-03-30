"""Tests for PCA projection module."""

import numpy as np
import pytest

from sidecar.tools.pca_projection import project_onto_pca


def _make_pca_fixtures(n_pca_snps=1000, n_components=10, n_ref=50):
    """Create synthetic PCA reference data."""
    rng = np.random.RandomState(42)

    pca_means = rng.uniform(0.5, 1.5, n_pca_snps)
    pca_stds = rng.uniform(0.1, 0.5, n_pca_snps)
    pca_loadings = rng.randn(n_pca_snps, n_components) * 0.01
    pca_valid_snp_indices = np.arange(n_pca_snps)
    pca_ref_coords = rng.randn(n_ref, n_components)
    pca_ref_pops = np.array(['Pop1'] * 25 + ['Pop2'] * 25)

    return {
        'pca_means': pca_means,
        'pca_stds': pca_stds,
        'pca_loadings': pca_loadings,
        'pca_valid_snp_indices': pca_valid_snp_indices,
        'pca_ref_coords': pca_ref_coords,
        'pca_ref_pops': pca_ref_pops,
    }


class TestProjectOntoPca:
    def test_basic_projection_shape(self):
        fixtures = _make_pca_fixtures(n_pca_snps=2000, n_components=10)
        dosages = [1] * 1500  # 1500 SNPs
        matched_indices = list(range(1500))

        result = project_onto_pca(
            dosages, matched_indices,
            **fixtures,
        )

        assert 'coordinates' in result
        assert len(result['coordinates']) == 10
        assert result['n_snps_used'] == 1500

    def test_zero_std_no_nan(self):
        """Regression test for C2: zero pca_stds should NOT produce NaN."""
        fixtures = _make_pca_fixtures(n_pca_snps=2000)
        # Set some stds to zero
        fixtures['pca_stds'][0:100] = 0.0

        dosages = [1] * 1500
        matched_indices = list(range(1500))

        result = project_onto_pca(dosages, matched_indices, **fixtures)

        coords = result['coordinates']
        assert all(np.isfinite(c) for c in coords), f"NaN or Inf in coordinates: {coords}"

    def test_too_few_snps_returns_zeros(self):
        """With <1000 overlapping SNPs, should return zero coordinates."""
        fixtures = _make_pca_fixtures(n_pca_snps=2000)
        dosages = [1] * 500
        matched_indices = list(range(500))

        result = project_onto_pca(dosages, matched_indices, **fixtures)

        assert result['n_snps_used'] == 500
        assert all(c == 0.0 for c in result['coordinates'])

    def test_reference_centroids_returned(self):
        fixtures = _make_pca_fixtures()
        dosages = [1] * 1000
        matched_indices = list(range(1000))

        result = project_onto_pca(dosages, matched_indices, **fixtures)

        assert 'reference_centroids' in result
        assert 'Pop1' in result['reference_centroids']
        assert 'Pop2' in result['reference_centroids']

    def test_imputed_snps_counted(self):
        fixtures = _make_pca_fixtures(n_pca_snps=2000)
        dosages = [1] * 1500
        matched_indices = list(range(1500))

        result = project_onto_pca(dosages, matched_indices, **fixtures)

        assert 'n_snps_imputed' in result
        assert result['n_snps_imputed'] == 500  # 2000 - 1500
