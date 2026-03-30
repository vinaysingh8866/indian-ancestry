"""Wrapper around the ADMIXTURE CLI for global ancestry estimation."""

from __future__ import annotations

import asyncio
import logging
import os
from pathlib import Path

import pandas as pd

logger = logging.getLogger("sidecar.tools.admixture")


async def run_admixture(
    bed_file: str,
    k: int,
    output_dir: str,
) -> str:
    """Run ADMIXTURE for a given K value.

    ADMIXTURE writes output files (.Q and .P) into the *current working
    directory*, so we ``cwd`` into ``output_dir`` and pass the absolute
    path to the .bed file.

    Args:
        bed_file: Path to the PLINK .bed file.
        k: Number of ancestral populations.
        output_dir: Directory where output files will be written.

    Returns:
        Path to the generated .Q file.

    Raises:
        RuntimeError: If ADMIXTURE exits with a non-zero code.
    """
    bed_abs = os.path.abspath(bed_file)
    os.makedirs(output_dir, exist_ok=True)

    cmd = ["admixture", bed_abs, str(k)]
    logger.info("Running: %s (cwd=%s)", " ".join(cmd), output_dir)

    proc = await asyncio.create_subprocess_exec(
        *cmd,
        cwd=output_dir,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout_bytes, stderr_bytes = await proc.communicate()
    stderr = stderr_bytes.decode("utf-8", errors="replace")

    if proc.returncode != 0:
        raise RuntimeError(
            f"ADMIXTURE failed (rc={proc.returncode}): {stderr[:500]}"
        )

    # ADMIXTURE names the output <bed_basename>.<K>.Q
    bed_stem = Path(bed_abs).stem
    q_path = os.path.join(output_dir, f"{bed_stem}.{k}.Q")
    logger.info("ADMIXTURE K=%d results: %s", k, q_path)
    return q_path


def parse_q_file(q_path: str, fam_path: str) -> list[dict]:
    """Parse an ADMIXTURE .Q file and attach sample IDs from a .fam file.

    Args:
        q_path: Path to the .Q file (space-delimited proportions).
        fam_path: Path to the PLINK .fam file (sample IDs in column 2).

    Returns:
        A list of dicts, one per sample::

            [
                {
                    "sample_id": "NA12878",
                    "proportions": [0.85, 0.10, 0.05],
                },
                ...
            ]
    """
    # Read .fam to get sample IDs (columns: FID IID ...)
    fam = pd.read_csv(
        fam_path,
        sep=r"\s+",
        header=None,
        usecols=[1],
        dtype=str,
    )
    sample_ids: list[str] = fam[1].tolist()

    # Read .Q — space-delimited, no header
    q_df = pd.read_csv(q_path, sep=r"\s+", header=None)

    if len(sample_ids) != len(q_df):
        raise ValueError(
            f"Mismatch: {len(sample_ids)} samples in .fam vs "
            f"{len(q_df)} rows in .Q"
        )

    results: list[dict] = []
    for sample_id, (_, row) in zip(sample_ids, q_df.iterrows(), strict=True):
        results.append({
            "sample_id": sample_id,
            "proportions": row.tolist(),
        })

    return results


async def run_cross_validation(
    bed_file: str,
    k_range: range,
    output_dir: str,
) -> dict[int, float]:
    """Run ADMIXTURE with cross-validation for a range of K values.

    Args:
        bed_file: Path to the PLINK .bed file.
        k_range: Range of K values to test (e.g., ``range(2, 8)``).
        output_dir: Directory for output files.

    Returns:
        Mapping from K to cross-validation error.

    Raises:
        RuntimeError: If any ADMIXTURE run fails.
    """
    bed_abs = os.path.abspath(bed_file)
    os.makedirs(output_dir, exist_ok=True)

    cv_errors: dict[int, float] = {}

    for k in k_range:
        cmd = ["admixture", "--cv", bed_abs, str(k)]
        logger.info("Running CV: %s (cwd=%s)", " ".join(cmd), output_dir)

        proc = await asyncio.create_subprocess_exec(
            *cmd,
            cwd=output_dir,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout_bytes, stderr_bytes = await proc.communicate()
        stdout = stdout_bytes.decode("utf-8", errors="replace")
        stderr = stderr_bytes.decode("utf-8", errors="replace")

        if proc.returncode != 0:
            raise RuntimeError(
                f"ADMIXTURE CV (K={k}) failed (rc={proc.returncode}): "
                f"{stderr[:500]}"
            )

        # Parse CV error from stdout — looks like:
        # "CV error (K=3): 0.12345"
        for line in (stdout + stderr).splitlines():
            if "CV error" in line:
                try:
                    cv_val = float(line.strip().split(":")[-1].strip())
                    cv_errors[k] = cv_val
                    logger.info("K=%d  CV error=%.5f", k, cv_val)
                except (ValueError, IndexError):
                    logger.warning("Could not parse CV error from line: %s", line)

    return cv_errors
