"""Wrapper around the bcftools CLI."""

from __future__ import annotations

import asyncio
import logging

logger = logging.getLogger("sidecar.tools.bcftools")


async def run_bcftools(
    args: list[str],
    cwd: str = ".",
) -> tuple[str, str, int]:
    """Execute ``bcftools <args>`` and return (stdout, stderr, returncode).

    Raises ``FileNotFoundError`` if bcftools is not on PATH.
    """
    cmd = ["bcftools", *args]
    logger.debug("Running: %s", " ".join(cmd))

    proc = await asyncio.create_subprocess_exec(
        *cmd,
        cwd=cwd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout_bytes, stderr_bytes = await proc.communicate()

    stdout = stdout_bytes.decode("utf-8", errors="replace")
    stderr = stderr_bytes.decode("utf-8", errors="replace")

    if proc.returncode != 0:
        logger.warning(
            "bcftools exited with code %d: %s",
            proc.returncode,
            stderr[:500],
        )

    return stdout, stderr, proc.returncode or 0


async def filter_vcf(
    input_vcf: str,
    output_vcf: str,
    samples_file: str,
) -> str:
    """Filter a VCF to a subset of samples.

    Args:
        input_vcf: Path to the input VCF (may be gzipped).
        output_vcf: Path for the filtered output VCF (.vcf.gz).
        samples_file: One-sample-per-line file of sample IDs to keep.

    Returns:
        Path to the output VCF on success.

    Raises:
        RuntimeError: If bcftools exits with a non-zero code.
    """
    args = [
        "view",
        "-S", samples_file,
        input_vcf,
        "-Oz",
        "-o", output_vcf,
    ]
    stdout, stderr, rc = await run_bcftools(args)
    if rc != 0:
        raise RuntimeError(f"bcftools view failed (rc={rc}): {stderr[:500]}")

    # Create tabix index
    await run_bcftools(["index", "-t", output_vcf])

    logger.info("Filtered VCF written to %s", output_vcf)
    return output_vcf


async def view_samples(vcf_path: str) -> list[str]:
    """Return the list of sample IDs present in a VCF file.

    Args:
        vcf_path: Path to a VCF or VCF.gz file.

    Returns:
        Sorted list of sample ID strings.

    Raises:
        RuntimeError: If bcftools exits with a non-zero code.
    """
    stdout, stderr, rc = await run_bcftools(["query", "-l", vcf_path])
    if rc != 0:
        raise RuntimeError(f"bcftools query failed (rc={rc}): {stderr[:500]}")

    samples = [s.strip() for s in stdout.splitlines() if s.strip()]
    logger.info("Found %d samples in %s", len(samples), vcf_path)
    return samples
