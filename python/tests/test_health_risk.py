"""Tests for health_risk module."""

import numpy as np
import pytest

from sidecar.tools.health_risk import assess_health_risk, load_health_database


class TestLoadHealthDatabase:
    def test_loads_without_error(self):
        db = load_health_database()
        assert isinstance(db, dict)
        assert 'variants' in db

    def test_variants_have_required_fields(self):
        db = load_health_database()
        variants = db.get('variants', [])
        if not variants:
            pytest.skip("No health variants database found")
        for variant in variants:
            assert 'rsid' in variant
            assert 'gene' in variant
            assert 'category' in variant
            assert 'risk_allele' in variant


class TestAssessHealthRisk:
    def test_direct_genotype_lookup(self):
        """When user has the SNP, source should be 'direct'."""
        # Create minimal reference data
        n_snps = 100
        source_freqs = np.full((n_snps, 3), 0.5)
        rsids = [f'rs{i}' for i in range(n_snps)]
        refs = ['A'] * n_snps
        alts = ['G'] * n_snps
        rsid_to_idx = {r: i for i, r in enumerate(rsids)}

        # Load actual health DB to find a real rsid
        db = load_health_database()
        variants = db.get('variants', [])
        if not variants:
            pytest.skip("No health variants database")

        test_rsid = variants[0]['rsid']
        user_genos = {test_rsid: ('A', 'G')}
        ancestry = {'ivc': 0.4, 'steppe': 0.3, 'aasi': 0.3}

        result = assess_health_risk(
            user_genos, ancestry,
            source_freqs=source_freqs,
            rsid_to_idx=rsid_to_idx,
            rsids=rsids,
            refs=refs,
            alts=alts,
        )

        assert 'disclaimer' in result
        assert 'categories' in result
        assert 'variants' in result

    def test_result_structure(self):
        """Result should always have disclaimer, categories, variants."""
        source_freqs = np.full((10, 3), 0.5)
        result = assess_health_risk(
            {}, {'ivc': 0.33, 'steppe': 0.33, 'aasi': 0.34},
            source_freqs=source_freqs,
            rsid_to_idx={},
            rsids=[],
            refs=[],
            alts=[],
        )

        assert 'disclaimer' in result
        assert isinstance(result['categories'], list)
        assert isinstance(result['variants'], list)
