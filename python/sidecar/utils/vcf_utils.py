"""VCF file utility functions.

Uses pysam for fast, indexed access to VCF/BCF files.
"""

from __future__ import annotations

import logging

import pysam

logger = logging.getLogger("sidecar.utils.vcf_utils")


def count_samples(vcf_path: str) -> int:
    """Return the number of samples in a VCF file.

    Args:
        vcf_path: Path to a VCF or VCF.gz file.

    Returns:
        Number of samples.
    """
    with pysam.VariantFile(vcf_path) as vcf:
        n = len(vcf.header.samples)
    logger.debug("%s contains %d samples", vcf_path, n)
    return n


def get_sample_ids(vcf_path: str) -> list[str]:
    """Return the list of sample IDs in a VCF file.

    Args:
        vcf_path: Path to a VCF or VCF.gz file.

    Returns:
        List of sample ID strings.
    """
    with pysam.VariantFile(vcf_path) as vcf:
        sample_ids = list(vcf.header.samples)
    logger.debug("%s: %d samples", vcf_path, len(sample_ids))
    return sample_ids


def get_chromosomes(vcf_path: str) -> list[str]:
    """Return the list of chromosomes (contigs) present in the VCF header.

    Args:
        vcf_path: Path to a VCF or VCF.gz file.

    Returns:
        List of chromosome/contig name strings.
    """
    with pysam.VariantFile(vcf_path) as vcf:
        chroms = list(vcf.header.contigs)
    logger.debug("%s: %d chromosomes", vcf_path, len(chroms))
    return chroms
