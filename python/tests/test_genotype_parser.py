"""Tests for genotype_parser module."""

import pytest
from sidecar.tools.genotype_parser import (
    detect_format,
    parse_23andme,
    parse_ancestrydna,
    match_and_convert,
    parse_genotype_file,
    _compute_dosage,
    AUTOSOMAL_CHROMS,
    VALID_ALLELES,
    COMPLEMENT,
    AMBIGUOUS_PAIRS,
)


class TestConstants:
    def test_autosomal_chroms_has_22_entries(self):
        assert len(AUTOSOMAL_CHROMS) == 22
        assert '1' in AUTOSOMAL_CHROMS
        assert '22' in AUTOSOMAL_CHROMS
        assert 'X' not in AUTOSOMAL_CHROMS
        assert '0' not in AUTOSOMAL_CHROMS

    def test_valid_alleles(self):
        assert VALID_ALLELES == frozenset({'A', 'C', 'G', 'T'})
        assert 'N' not in VALID_ALLELES
        assert '0' not in VALID_ALLELES

    def test_complement_map(self):
        assert COMPLEMENT['A'] == 'T'
        assert COMPLEMENT['T'] == 'A'
        assert COMPLEMENT['C'] == 'G'
        assert COMPLEMENT['G'] == 'C'

    def test_ambiguous_pairs(self):
        assert ('A', 'T') in AMBIGUOUS_PAIRS
        assert ('C', 'G') in AMBIGUOUS_PAIRS
        assert ('A', 'C') not in AMBIGUOUS_PAIRS


class TestDetectFormat:
    def test_detect_23andme(self, sample_23andme_file):
        assert detect_format(sample_23andme_file) == '23andme'

    def test_detect_ancestrydna(self, sample_ancestrydna_file):
        assert detect_format(sample_ancestrydna_file) == 'ancestrydna'

    def test_detect_by_columns(self, tmp_dir):
        """5-column tab-separated data without header -> ancestrydna."""
        path = tmp_dir / "test.txt"
        path.write_text("rs123\t1\t100\tA\tG\n")
        assert detect_format(str(path)) == 'ancestrydna'

    def test_detect_by_columns_4col(self, tmp_dir):
        """4-column tab-separated data without header -> 23andme."""
        path = tmp_dir / "test.txt"
        path.write_text("rs123\t1\t100\tAG\n")
        assert detect_format(str(path)) == '23andme'


class TestParse23andMe:
    def test_basic_parsing(self, sample_23andme_file):
        genos = parse_23andme(sample_23andme_file)
        assert 'rs3094315' in genos
        assert genos['rs3094315'] == ('A', 'G')
        assert genos['rs12562034'] == ('A', 'A')
        assert genos['rs3934834'] == ('C', 'C')

    def test_skips_no_calls(self, sample_23andme_file):
        genos = parse_23andme(sample_23andme_file)
        # rs11260588 has genotype '--', should be skipped
        assert 'rs11260588' not in genos

    def test_skips_non_autosomal(self, sample_23andme_file):
        genos = parse_23andme(sample_23andme_file)
        # rs6687776 is on X chromosome, should be skipped
        assert 'rs6687776' not in genos

    def test_skips_invalid_alleles(self, sample_23andme_file):
        genos = parse_23andme(sample_23andme_file)
        # rs9999999 has genotype 'NN', should be skipped
        assert 'rs9999999' not in genos

    def test_count(self, sample_23andme_file):
        genos = parse_23andme(sample_23andme_file)
        assert len(genos) == 5  # 5 valid autosomal SNPs


class TestParseAncestryDNA:
    def test_basic_parsing(self, sample_ancestrydna_file):
        genos = parse_ancestrydna(sample_ancestrydna_file)
        assert genos['rs3094315'] == ('A', 'G')
        assert genos['rs3934834'] == ('C', 'C')

    def test_skips_non_autosomal(self, sample_ancestrydna_file):
        genos = parse_ancestrydna(sample_ancestrydna_file)
        assert 'rs6687776' not in genos

    def test_skips_zero_alleles(self, sample_ancestrydna_file):
        genos = parse_ancestrydna(sample_ancestrydna_file)
        # rs0000001 has alleles 0/0 which should be filtered by VALID_ALLELES check
        assert 'rs0000001' not in genos

    def test_count(self, sample_ancestrydna_file):
        genos = parse_ancestrydna(sample_ancestrydna_file)
        assert len(genos) == 5


class TestComputeDosage:
    def test_hom_ref(self):
        assert _compute_dosage('A', 'A', 'A', 'G') == 2

    def test_het(self):
        assert _compute_dosage('A', 'G', 'A', 'G') == 1
        assert _compute_dosage('G', 'A', 'A', 'G') == 1

    def test_hom_alt(self):
        assert _compute_dosage('G', 'G', 'A', 'G') == 0

    def test_mismatch(self):
        assert _compute_dosage('T', 'T', 'A', 'G') is None

    def test_partial_match(self):
        assert _compute_dosage('A', 'T', 'A', 'G') is None


class TestMatchAndConvert:
    def test_direct_match(self):
        genotypes = {'rs1': ('A', 'G'), 'rs2': ('C', 'C')}
        rsids = ['rs1', 'rs2', 'rs3']
        refs = ['A', 'C', 'T']
        alts = ['G', 'T', 'A']
        rsid_to_idx = {'rs1': 0, 'rs2': 1, 'rs3': 2}

        indices, dosages, meta = match_and_convert(genotypes, rsids, refs, alts, rsid_to_idx)
        assert 0 in indices  # rs1 matched
        assert 1 in indices  # rs2 matched
        i1 = indices.index(0)
        assert dosages[i1] == 1  # het for rs1

    def test_skips_ambiguous_snps(self):
        genotypes = {'rs1': ('A', 'T')}
        rsids = ['rs1']
        refs = ['A']
        alts = ['T']  # A/T is ambiguous
        rsid_to_idx = {'rs1': 0}

        indices, dosages, meta = match_and_convert(genotypes, rsids, refs, alts, rsid_to_idx)
        assert len(indices) == 0
        assert meta['n_ambiguous_skipped'] == 1

    def test_strand_flip(self):
        # User has T/C (complement of A/G), ref is A/G
        genotypes = {'rs1': ('T', 'C')}
        rsids = ['rs1']
        refs = ['A']
        alts = ['G']
        rsid_to_idx = {'rs1': 0}

        indices, dosages, meta = match_and_convert(genotypes, rsids, refs, alts, rsid_to_idx)
        assert len(indices) == 1
        assert dosages[0] == 1  # het
        assert meta['n_strand_flipped'] == 1

    def test_unmatched_rsid(self):
        genotypes = {'rs999': ('A', 'G')}
        rsids = ['rs1']
        refs = ['A']
        alts = ['G']
        rsid_to_idx = {'rs1': 0}

        indices, dosages, meta = match_and_convert(genotypes, rsids, refs, alts, rsid_to_idx)
        assert len(indices) == 0


class TestParseGenotypeFile:
    def test_returns_4_tuple(self, sample_23andme_file):
        rsids = ['rs3094315', 'rs12562034']
        refs = ['A', 'A']
        alts = ['G', 'C']
        rsid_to_idx = {'rs3094315': 0, 'rs12562034': 1}

        result = parse_genotype_file(sample_23andme_file, rsids, refs, alts, rsid_to_idx)
        assert len(result) == 4  # (matched_indices, dosages, metadata, genotypes)
        matched_indices, dosages, metadata, genotypes = result
        assert isinstance(genotypes, dict)
        assert 'rs3094315' in genotypes
        assert metadata['format'] == '23andme'

    def test_ancestrydna_format_detection(self, sample_ancestrydna_file):
        rsids = ['rs3094315']
        refs = ['A']
        alts = ['G']
        rsid_to_idx = {'rs3094315': 0}

        _, _, metadata, _ = parse_genotype_file(
            sample_ancestrydna_file, rsids, refs, alts, rsid_to_idx
        )
        assert metadata['format'] == 'ancestrydna'
