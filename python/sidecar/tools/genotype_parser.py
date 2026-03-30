"""Parse consumer genotype files (23andMe, AncestryDNA) into dosage format."""

import logging
from pathlib import Path

logger = logging.getLogger(__name__)

# Complement map for strand flips
COMPLEMENT = {'A': 'T', 'T': 'A', 'C': 'G', 'G': 'C'}

# Ambiguous SNPs (A/T or C/G) — skip these to avoid strand issues
AMBIGUOUS_PAIRS = {('A', 'T'), ('T', 'A'), ('C', 'G'), ('G', 'C')}

# Valid alleles and autosomal chromosomes (pre-computed for hot-loop performance)
VALID_ALLELES = frozenset('ACGT')
AUTOSOMAL_CHROMS = frozenset(str(c) for c in range(1, 23))


def detect_format(file_path: str) -> str:
    """Detect genotype file format from header lines."""
    with open(file_path) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            if line.startswith('#'):
                if 'AncestryDNA' in line:
                    return 'ancestrydna'
                if '23andMe' in line or '23andme' in line:
                    return '23andme'
                continue
            # First data line
            parts = line.split('\t')
            if len(parts) == 5:
                return 'ancestrydna'
            return '23andme'
    return '23andme'


def parse_23andme(file_path: str) -> dict:
    """Parse 23andMe raw data file.

    Format: rsid  chromosome  position  genotype
    Example: rs3094315  1  752566  AG

    Returns: {rsid: (allele1, allele2)} for autosomal SNPs
    """
    genotypes = {}
    n_lines = 0
    n_skipped = 0

    with open(file_path) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            n_lines += 1

            parts = line.split('\t')
            if len(parts) < 4:
                n_skipped += 1
                continue

            rsid = parts[0]
            chrom = parts[1]
            genotype = parts[3].strip()

            # Skip non-autosomal
            if chrom not in AUTOSOMAL_CHROMS:
                continue

            # Skip no-calls and indels
            if genotype in ('--', '..', 'DD', 'DI', 'II', 'D', 'I', ''):
                continue
            if len(genotype) != 2:
                continue
            if genotype[0] not in VALID_ALLELES or genotype[1] not in VALID_ALLELES:
                continue

            genotypes[rsid] = (genotype[0], genotype[1])

    logger.info(f"23andMe: {n_lines} lines, {len(genotypes)} autosomal genotypes, {n_skipped} skipped")
    return genotypes


def parse_ancestrydna(file_path: str) -> dict:
    """Parse AncestryDNA raw data file.

    Format: rsid  chromosome  position  allele1  allele2
    Example: rs3094315  1  752566  A  G

    Returns: {rsid: (allele1, allele2)}
    """
    genotypes = {}
    n_lines = 0

    with open(file_path) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            n_lines += 1

            parts = line.split('\t')
            if len(parts) < 5:
                continue

            rsid = parts[0]
            chrom = parts[1]
            a1 = parts[3].strip()
            a2 = parts[4].strip()

            if chrom not in AUTOSOMAL_CHROMS:
                continue
            if a1 not in VALID_ALLELES or a2 not in VALID_ALLELES:
                continue

            genotypes[rsid] = (a1, a2)

    logger.info(f"AncestryDNA: {n_lines} lines, {len(genotypes)} autosomal genotypes")
    return genotypes


def match_and_convert(genotypes: dict, rsids: list, refs: list, alts: list,
                      rsid_to_idx: dict) -> tuple:
    """Match consumer genotypes against reference panel and convert to dosage.

    EIGENSTRAT dosage: 2 = hom_ref, 1 = het, 0 = hom_alt

    Returns: (matched_indices, dosages, metadata)
        matched_indices: list of reference SNP indices
        dosages: list of EIGENSTRAT dosage values (0, 1, 2)
        metadata: dict with matching statistics
    """
    matched_indices = []
    dosages = []
    n_ambiguous = 0
    n_allele_mismatch = 0
    n_strand_flip = 0

    for rsid, (a1, a2) in genotypes.items():
        if rsid not in rsid_to_idx:
            continue

        idx = rsid_to_idx[rsid]
        ref = refs[idx]
        alt = alts[idx]

        # Skip ambiguous A/T and C/G SNPs
        if (ref, alt) in AMBIGUOUS_PAIRS:
            n_ambiguous += 1
            continue

        # Try direct match
        dosage = _compute_dosage(a1, a2, ref, alt)
        if dosage is not None:
            matched_indices.append(idx)
            dosages.append(dosage)
            continue

        # Try complement (strand flip)
        a1c = COMPLEMENT.get(a1)
        a2c = COMPLEMENT.get(a2)
        if a1c and a2c:
            dosage = _compute_dosage(a1c, a2c, ref, alt)
            if dosage is not None:
                matched_indices.append(idx)
                dosages.append(dosage)
                n_strand_flip += 1
                continue

        n_allele_mismatch += 1

    metadata = {
        'n_in_file': len(genotypes),
        'n_matched': len(matched_indices),
        'n_ambiguous_skipped': n_ambiguous,
        'n_allele_mismatch': n_allele_mismatch,
        'n_strand_flipped': n_strand_flip,
    }

    logger.info(f"Matched {len(matched_indices)} SNPs "
                f"({n_ambiguous} ambiguous skipped, "
                f"{n_strand_flip} strand-flipped, "
                f"{n_allele_mismatch} allele mismatches)")

    return matched_indices, dosages, metadata


def _compute_dosage(a1, a2, ref, alt):
    """Compute EIGENSTRAT dosage from diploid genotype.

    Returns: 2 (hom_ref), 1 (het), 0 (hom_alt), or None if alleles don't match.
    """
    ref_count = (1 if a1 == ref else 0) + (1 if a2 == ref else 0)
    alt_count = (1 if a1 == alt else 0) + (1 if a2 == alt else 0)

    if ref_count + alt_count != 2:
        return None  # alleles don't match ref/alt

    return ref_count  # 2=hom_ref, 1=het, 0=hom_alt


def parse_genotype_file(file_path: str, rsids: list, refs: list, alts: list,
                        rsid_to_idx: dict) -> tuple:
    """Full pipeline: detect format, parse, match, convert.

    Returns: (matched_indices, dosages, metadata, genotypes)
        genotypes: raw {rsid: (a1, a2)} dict for downstream use (e.g. health risk)
    """
    fmt = detect_format(file_path)
    logger.info(f"Detected format: {fmt}")

    if fmt == 'ancestrydna':
        genotypes = parse_ancestrydna(file_path)
    else:
        genotypes = parse_23andme(file_path)

    matched_indices, dosages, metadata = match_and_convert(
        genotypes, rsids, refs, alts, rsid_to_idx
    )
    metadata['format'] = fmt

    return matched_indices, dosages, metadata, genotypes
