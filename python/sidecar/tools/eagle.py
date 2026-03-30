"""Wrapper around the Eagle CLI for statistical phasing."""

from __future__ import annotations

import asyncio
import logging
import os
from pathlib import Path

logger = logging.getLogger("sidecar.tools.eagle")


async def phase_chromosome(
    vcf: str,
    output: str,
    chromosome: str,
    genetic_map: str,
) -> str:
    """Phase a single chromosome using Eagle.

    Args:
        vcf: Path to the input VCF (may be gzipped).
        output: Path for the phased output VCF.
        chromosome: Chromosome identifier (e.g. "22").
        genetic_map: Path to the genetic map file for this chromosome.

    Returns:
        Path to the phased output VCF.

    Raises:
        RuntimeError: If Eagle exits with a non-zero code.
    """
    cmd = [
        "eagle",
        "--vcf", vcf,
        "--geneticMapFile", genetic_map,
        "--chrom", chromosome,
        "--outPrefix", output,
        "--numThreads", "4",
    ]
    logger.info("Phasing chr%s: %s", chromosome, " ".join(cmd))

    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout_bytes, stderr_bytes = await proc.communicate()
    stderr = stderr_bytes.decode("utf-8", errors="replace")

    if proc.returncode != 0:
        raise RuntimeError(
            f"Eagle phasing (chr{chromosome}) failed "
            f"(rc={proc.returncode}): {stderr[:500]}"
        )

    # Eagle appends .vcf.gz to the outPrefix
    out_path = f"{output}.vcf.gz"
    logger.info("Phased chr%s -> %s", chromosome, out_path)
    return out_path


async def phase_all(
    vcf_dir: str,
    output_dir: str,
    genetic_map_dir: str,
) -> list[str]:
    """Phase all autosomal chromosomes (1-22).

    Expects the following file naming conventions:
      - Input VCFs:    ``{vcf_dir}/chr{N}.vcf.gz``
      - Genetic maps:  ``{genetic_map_dir}/genetic_map_chr{N}_combined_b37.txt``

    Chromosomes are phased sequentially to avoid excessive memory use.

    Args:
        vcf_dir: Directory containing per-chromosome VCFs.
        output_dir: Directory for phased output VCFs.
        genetic_map_dir: Directory containing Eagle genetic map files.

    Returns:
        List of paths to the phased output VCFs.

    Raises:
        RuntimeError: If any phasing step fails.
    """
    os.makedirs(output_dir, exist_ok=True)
    phased_files: list[str] = []

    for chrom_num in range(1, 23):
        chrom = str(chrom_num)
        input_vcf = os.path.join(vcf_dir, f"chr{chrom}.vcf.gz")

        if not Path(input_vcf).exists():
            logger.warning("Skipping chr%s — input VCF not found: %s", chrom, input_vcf)
            continue

        output_prefix = os.path.join(output_dir, f"chr{chrom}_phased")
        genetic_map = os.path.join(
            genetic_map_dir,
            f"genetic_map_chr{chrom}_combined_b37.txt",
        )

        if not Path(genetic_map).exists():
            logger.warning(
                "Skipping chr%s — genetic map not found: %s", chrom, genetic_map
            )
            continue

        out_path = await phase_chromosome(
            vcf=input_vcf,
            output=output_prefix,
            chromosome=chrom,
            genetic_map=genetic_map,
        )
        phased_files.append(out_path)

    logger.info("Phased %d chromosomes", len(phased_files))
    return phased_files
