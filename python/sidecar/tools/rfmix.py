"""Wrapper around the RFMix CLI for local ancestry inference."""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path

import pandas as pd

logger = logging.getLogger("sidecar.tools.rfmix")


async def run_rfmix(
    query_vcf: str,
    ref_vcf: str,
    sample_map: str,
    genetic_map: str,
    output: str,
    chromosome: str,
) -> str:
    """Run RFMix2 for a single chromosome.

    Args:
        query_vcf: Phased VCF of query (admixed) individuals.
        ref_vcf: Phased VCF of reference panel individuals.
        sample_map: Tab-delimited file mapping reference samples to populations.
        genetic_map: Genetic map file for this chromosome.
        output: Output prefix (RFMix appends .msp.tsv, .fb.tsv, etc.).
        chromosome: Chromosome identifier (e.g. "22").

    Returns:
        The output prefix.

    Raises:
        RuntimeError: If RFMix exits with a non-zero code.
    """
    cmd = [
        "rfmix",
        "-f", query_vcf,
        "-r", ref_vcf,
        "-m", sample_map,
        "-g", genetic_map,
        "-o", output,
        "--chromosome", chromosome,
        "--n-threads", "4",
    ]
    logger.info("RFMix chr%s: %s", chromosome, " ".join(cmd))

    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout_bytes, stderr_bytes = await proc.communicate()
    stderr = stderr_bytes.decode("utf-8", errors="replace")

    if proc.returncode != 0:
        raise RuntimeError(
            f"RFMix (chr{chromosome}) failed "
            f"(rc={proc.returncode}): {stderr[:500]}"
        )

    logger.info("RFMix chr%s complete -> %s.*", chromosome, output)
    return output


def parse_msp(msp_file: str) -> list[dict]:
    """Parse an RFMix .msp.tsv file into ancestry segments.

    The .msp file contains the most-likely ancestry assignment for each
    genomic window and each haplotype.

    Args:
        msp_file: Path to the .msp.tsv output from RFMix.

    Returns:
        A list of segment dicts::

            [
                {
                    "sample": "NA12878",
                    "haplotype": 0,
                    "chromosome": "22",
                    "start_bp": 16050075,
                    "end_bp": 16893692,
                    "start_cm": 0.0,
                    "end_cm": 0.837,
                    "ancestry": 1,
                },
                ...
            ]
    """
    segments: list[dict] = []

    with open(msp_file) as fh:
        # First line is a comment with column header metadata
        header_comment = fh.readline()  # #reference_panel_population: ...
        header_line = fh.readline()     # #chm  spos  epos  sgpos  egpos  n_snps  <sample>.0  <sample>.1 ...
        if header_line.startswith("#"):
            header_line = header_line.lstrip("#").strip()
        columns = header_line.split("\t")

        # Identify sample haplotype columns (everything after the 6 fixed columns)
        fixed_cols = 6
        hap_columns = columns[fixed_cols:]

        for line in fh:
            if line.startswith("#"):
                continue
            parts = line.strip().split("\t")
            if len(parts) < fixed_cols + 1:
                continue

            chrom = parts[0]
            start_bp = int(parts[1])
            end_bp = int(parts[2])
            start_cm = float(parts[3])
            end_cm = float(parts[4])
            # n_snps = int(parts[5])

            for i, hap_col in enumerate(hap_columns):
                if fixed_cols + i >= len(parts):
                    break
                ancestry = int(parts[fixed_cols + i])

                # Parse sample name and haplotype index from column header
                # Format: "SAMPLE.0" or "SAMPLE.1"
                if "." in hap_col:
                    sample_name, hap_str = hap_col.rsplit(".", 1)
                    hap_idx = int(hap_str)
                else:
                    sample_name = hap_col
                    hap_idx = 0

                segments.append({
                    "sample": sample_name,
                    "haplotype": hap_idx,
                    "chromosome": chrom,
                    "start_bp": start_bp,
                    "end_bp": end_bp,
                    "start_cm": start_cm,
                    "end_cm": end_cm,
                    "ancestry": ancestry,
                })

    logger.info("Parsed %d ancestry segments from %s", len(segments), msp_file)
    return segments


def parse_fb(fb_file: str) -> list[dict]:
    """Parse an RFMix .fb.tsv (forward-backward) file.

    The .fb file contains posterior probabilities for each ancestry at
    each genomic position, for each sample haplotype.

    Args:
        fb_file: Path to the .fb.tsv output from RFMix.

    Returns:
        A list of dicts, one per genomic position::

            [
                {
                    "chromosome": "22",
                    "position": 16050075,
                    "genetic_pos": 0.0,
                    "probabilities": {
                        "NA12878.0": [0.95, 0.05],
                        "NA12878.1": [0.10, 0.90],
                    },
                },
                ...
            ]
    """
    results: list[dict] = []

    with open(fb_file) as fh:
        # First line: comment with ancestry order
        ancestry_comment = fh.readline()  # #reference_panel_population: POP1 POP2 ...
        n_ancestries = 0
        if "reference_panel_population" in ancestry_comment:
            pops = ancestry_comment.strip().split(":::")[-1].strip().split("\t")
            # Fallback: just count from the data
            n_ancestries = len(pops) if pops and pops[0] else 0

        header_line = fh.readline()
        if header_line.startswith("#"):
            header_line = header_line.lstrip("#").strip()
        columns = header_line.split("\t")

        # Fixed columns: chromosome, physical_position, genetic_position
        fixed_cols = 3
        hap_prob_columns = columns[fixed_cols:]

        # Each haplotype has n_ancestries probability columns
        # Determine n_ancestries from column names if not yet known
        if n_ancestries == 0:
            # Columns are like: SAMPLE.0:::POP1, SAMPLE.0:::POP2, SAMPLE.1:::POP1, ...
            # Count unique populations for the first sample
            first_sample_cols = []
            if hap_prob_columns:
                first_prefix = hap_prob_columns[0].split(":::")[0]
                for col in hap_prob_columns:
                    if col.startswith(first_prefix + ":::"):
                        first_sample_cols.append(col)
                    else:
                        break
                n_ancestries = len(first_sample_cols)

        if n_ancestries == 0:
            logger.warning("Could not determine number of ancestries from %s", fb_file)
            return results

        for line in fh:
            if line.startswith("#"):
                continue
            parts = line.strip().split("\t")
            if len(parts) < fixed_cols + 1:
                continue

            chrom = parts[0]
            position = int(parts[1])
            genetic_pos = float(parts[2])

            probabilities: dict[str, list[float]] = {}
            prob_values = parts[fixed_cols:]

            # Group probability values by haplotype
            for i in range(0, len(prob_values), n_ancestries):
                if i + n_ancestries > len(prob_values):
                    break
                col_idx = i // n_ancestries
                if col_idx < len(hap_prob_columns):
                    hap_name = hap_prob_columns[i].split(":::")[0]
                else:
                    hap_name = f"hap_{col_idx}"

                probs = [float(prob_values[i + j]) for j in range(n_ancestries)]
                probabilities[hap_name] = probs

            results.append({
                "chromosome": chrom,
                "position": position,
                "genetic_pos": genetic_pos,
                "probabilities": probabilities,
            })

    logger.info("Parsed %d positions from %s", len(results), fb_file)
    return results
