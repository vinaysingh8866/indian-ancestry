"""Data format conversion utilities.

Helpers for converting between VCF and PLINK binary formats using
plink2 under the hood.
"""

from __future__ import annotations

import asyncio
import logging

logger = logging.getLogger("sidecar.utils.data_convert")


async def _run(cmd: list[str]) -> tuple[str, str, int]:
    """Run a subprocess and return (stdout, stderr, returncode)."""
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout_bytes, stderr_bytes = await proc.communicate()
    return (
        stdout_bytes.decode("utf-8", errors="replace"),
        stderr_bytes.decode("utf-8", errors="replace"),
        proc.returncode or 0,
    )


async def vcf_to_plink(vcf_path: str, output_prefix: str) -> str:
    """Convert a VCF file to PLINK binary format (.bed/.bim/.fam).

    Args:
        vcf_path: Path to input VCF (may be gzipped).
        output_prefix: Prefix for the output .bed/.bim/.fam files.

    Returns:
        The output prefix on success.

    Raises:
        RuntimeError: If plink2 exits with a non-zero code.
    """
    cmd = [
        "plink2",
        "--vcf", vcf_path,
        "--make-bed",
        "--out", output_prefix,
    ]
    logger.info("Converting VCF -> PLINK: %s -> %s", vcf_path, output_prefix)

    stdout, stderr, rc = await _run(cmd)
    if rc != 0:
        raise RuntimeError(f"VCF-to-PLINK conversion failed (rc={rc}): {stderr[:500]}")

    logger.info("PLINK files written: %s.{bed,bim,fam}", output_prefix)
    return output_prefix


async def plink_to_vcf(bed_prefix: str, output_path: str) -> str:
    """Convert a PLINK binary dataset to VCF format.

    Args:
        bed_prefix: Prefix for the input .bed/.bim/.fam files.
        output_path: Path for the output VCF file (.vcf or .vcf.gz).

    Returns:
        Path to the output VCF on success.

    Raises:
        RuntimeError: If plink2 exits with a non-zero code.
    """
    # Determine output format args (must be separate args, not a single string)
    if output_path.endswith(".vcf.gz") or output_path.endswith(".bcf"):
        export_args = ["vcf", "bgz"]
    else:
        export_args = ["vcf"]

    cmd = [
        "plink2",
        "--bfile", bed_prefix,
        "--export", *export_args,
        "--out", output_path.removesuffix(".vcf.gz").removesuffix(".vcf"),
    ]
    logger.info("Converting PLINK -> VCF: %s -> %s", bed_prefix, output_path)

    stdout, stderr, rc = await _run(cmd)
    if rc != 0:
        raise RuntimeError(f"PLINK-to-VCF conversion failed (rc={rc}): {stderr[:500]}")

    logger.info("VCF written: %s", output_path)
    return output_path
