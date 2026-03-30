"""Wrapper around the plink2 CLI."""

from __future__ import annotations

import asyncio
import logging

logger = logging.getLogger("sidecar.tools.plink")


async def run_plink(
    args: list[str],
    cwd: str = ".",
) -> tuple[str, str, int]:
    """Execute ``plink2 <args>`` and return (stdout, stderr, returncode).

    Raises ``FileNotFoundError`` if plink2 is not on PATH.
    """
    cmd = ["plink2", *args]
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
            "plink2 exited with code %d: %s",
            proc.returncode,
            stderr[:500],
        )

    return stdout, stderr, proc.returncode or 0


async def compute_pca(
    bed_file: str,
    output_prefix: str,
    n_components: int = 20,
) -> str:
    """Run PCA on a PLINK bed file.

    Args:
        bed_file: Path to the .bed file (without extension).
        output_prefix: Prefix for output files (.eigenval, .eigenvec).
        n_components: Number of principal components to compute.

    Returns:
        The output prefix on success.

    Raises:
        RuntimeError: If plink2 exits with a non-zero code.
    """
    args = [
        "--bfile", bed_file,
        "--pca", str(n_components),
        "--out", output_prefix,
    ]
    stdout, stderr, rc = await run_plink(args)
    if rc != 0:
        raise RuntimeError(f"plink2 PCA failed (rc={rc}): {stderr[:500]}")

    logger.info("PCA results written to %s.eigen*", output_prefix)
    return output_prefix


async def qc_filter(
    input_prefix: str,
    output_prefix: str,
    maf: float = 0.01,
    geno: float = 0.05,
) -> str:
    """Apply standard QC filters to a PLINK dataset.

    Args:
        input_prefix: Input .bed/.bim/.fam prefix.
        output_prefix: Output prefix for filtered dataset.
        maf: Minor allele frequency threshold.
        geno: Maximum per-variant missing call rate.

    Returns:
        The output prefix on success.

    Raises:
        RuntimeError: If plink2 exits with a non-zero code.
    """
    args = [
        "--bfile", input_prefix,
        "--maf", str(maf),
        "--geno", str(geno),
        "--make-bed",
        "--out", output_prefix,
    ]
    stdout, stderr, rc = await run_plink(args)
    if rc != 0:
        raise RuntimeError(f"plink2 QC failed (rc={rc}): {stderr[:500]}")

    logger.info("QC-filtered dataset written to %s", output_prefix)
    return output_prefix


async def ld_prune(
    input_prefix: str,
    output_prefix: str,
    window: int = 50,
    step: int = 5,
    r2: float = 0.5,
) -> str:
    """LD-prune a PLINK dataset.

    Uses a two-pass approach: first identify variants in approximate
    linkage equilibrium, then extract them.

    Args:
        input_prefix: Input .bed/.bim/.fam prefix.
        output_prefix: Output prefix for pruned dataset.
        window: Window size in variant count units.
        step: Step size (variants) for the sliding window.
        r2: r-squared threshold for pruning.

    Returns:
        The output prefix on success.

    Raises:
        RuntimeError: If plink2 exits with a non-zero code.
    """
    # Pass 1: generate prune.in / prune.out lists
    prune_prefix = f"{output_prefix}_ldprune_tmp"
    args_prune = [
        "--bfile", input_prefix,
        "--indep-pairwise", str(window), str(step), str(r2),
        "--out", prune_prefix,
    ]
    stdout, stderr, rc = await run_plink(args_prune)
    if rc != 0:
        raise RuntimeError(f"plink2 LD-prune step 1 failed (rc={rc}): {stderr[:500]}")

    # Pass 2: extract pruned variants
    args_extract = [
        "--bfile", input_prefix,
        "--extract", f"{prune_prefix}.prune.in",
        "--make-bed",
        "--out", output_prefix,
    ]
    stdout, stderr, rc = await run_plink(args_extract)
    if rc != 0:
        raise RuntimeError(f"plink2 LD-prune step 2 failed (rc={rc}): {stderr[:500]}")

    logger.info("LD-pruned dataset written to %s", output_prefix)
    return output_prefix
