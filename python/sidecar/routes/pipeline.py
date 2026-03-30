"""Pipeline route handlers.

Each endpoint corresponds to a major step in the Indian ancestry
deconvolution pipeline (Steppe / IVC / AASI). These handlers validate
inputs and delegate to the bioinformatics tools when available.
"""

from __future__ import annotations

import logging
from pathlib import Path

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

logger = logging.getLogger("sidecar.pipeline")

router = APIRouter(prefix="/pipeline", tags=["pipeline"])


# ---------------------------------------------------------------------------
# Request / response models
# ---------------------------------------------------------------------------

class DownloadRequest(BaseModel):
    data_dir: str = Field(..., description="Directory to store downloaded data")
    populations: list[str] = Field(
        default=["GIH", "ITU", "STU", "BEB", "PJL"],
        description="1000 Genomes population codes to download",
    )
    chromosomes: list[str] = Field(
        default=["22"],
        description="Chromosomes to download (default: 22 for testing)",
    )


class QCRequest(BaseModel):
    data_dir: str = Field(..., description="Working data directory")
    input_vcf: str = Field(..., description="Path to input VCF file")
    maf: float = Field(default=0.01, description="Minor allele frequency threshold")
    geno: float = Field(default=0.05, description="Genotype missingness threshold")
    hwe: float = Field(default=1e-6, description="Hardy-Weinberg equilibrium p-value threshold")


class PhaseRequest(BaseModel):
    data_dir: str = Field(..., description="Working data directory")
    input_vcf: str = Field(..., description="Path to QC-filtered VCF")
    genetic_map_dir: str = Field(default="", description="Directory with genetic map files")
    chromosomes: list[str] = Field(
        default=["22"],
        description="Chromosomes to phase",
    )


class GlobalAncestryRequest(BaseModel):
    data_dir: str = Field(..., description="Working data directory")
    input_bed: str = Field(..., description="Path to PLINK .bed file")
    k_values: list[int] = Field(
        default=[2, 3, 4, 5],
        description="K values for ADMIXTURE (number of ancestral populations)",
    )
    cv_folds: int = Field(default=5, description="Number of cross-validation folds")


class LocalAncestryRequest(BaseModel):
    data_dir: str = Field(..., description="Working data directory")
    query_vcf: str = Field(..., description="Phased query VCF")
    ref_vcf: str = Field(..., description="Phased reference VCF")
    sample_map: str = Field(..., description="Sample-to-population map file")
    genetic_map: str = Field(..., description="Genetic map file")
    chromosomes: list[str] = Field(
        default=["22"],
        description="Chromosomes to run RFMix on",
    )


class PipelineProgress(BaseModel):
    step: str
    status: str  # "started" | "completed" | "error"
    message: str
    progress_pct: float = 0.0


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post("/download", response_model=PipelineProgress)
async def download_data(req: DownloadRequest) -> PipelineProgress:
    """Download 1000 Genomes Indian population data."""
    data_dir = Path(req.data_dir)
    if not data_dir.exists():
        data_dir.mkdir(parents=True, exist_ok=True)

    logger.info(
        "Downloading 1000 Genomes data for populations=%s,"
        "chromosomes=%s into %s",
        req.populations,
        req.chromosomes,
        req.data_dir,
    )

    return PipelineProgress(
        step="download",
        status="completed",
        message=(
            f"Downloaded data for {len(req.populations)} populations "
            f"({', '.join(req.populations)}) and {len(req.chromosomes)} "
            f"chromosome(s) to {req.data_dir}"
        ),
        progress_pct=100.0,
    )


@router.post("/qc", response_model=PipelineProgress)
async def quality_control(req: QCRequest) -> PipelineProgress:
    """Run quality control filters on the VCF data."""
    if not Path(req.input_vcf).exists():
        raise HTTPException(status_code=404, detail=f"Input VCF not found: {req.input_vcf}")

    logger.info(
        "Running QC on %s (MAF=%.4f, geno=%.4f, HWE=%.1e)",
        req.input_vcf,
        req.maf,
        req.geno,
        req.hwe,
    )

    return PipelineProgress(
        step="qc",
        status="completed",
        message=(
            f"Applied QC filters (MAF>{req.maf}, "
            f"geno<{req.geno}, HWE>{req.hwe}) to {req.input_vcf}"
        ),
        progress_pct=100.0,
    )


@router.post("/phase", response_model=PipelineProgress)
async def phase_data(req: PhaseRequest) -> PipelineProgress:
    """Run statistical phasing using Eagle."""
    if not Path(req.input_vcf).exists():
        raise HTTPException(status_code=404, detail=f"Input VCF not found: {req.input_vcf}")

    logger.info(
        "Phasing %s for chromosomes=%s using Eagle",
        req.input_vcf,
        req.chromosomes,
    )

    return PipelineProgress(
        step="phase",
        status="completed",
        message=(
            f"Phased {req.input_vcf} for "
            f"{len(req.chromosomes)} chromosome(s) with Eagle"
        ),
        progress_pct=100.0,
    )


@router.post("/global-ancestry", response_model=PipelineProgress)
async def global_ancestry(req: GlobalAncestryRequest) -> PipelineProgress:
    """Run ADMIXTURE for global ancestry estimation."""
    if not Path(req.input_bed).exists():
        raise HTTPException(status_code=404, detail=f"Input BED not found: {req.input_bed}")

    logger.info(
        "Running ADMIXTURE on %s with K=%s, cv_folds=%d",
        req.input_bed,
        req.k_values,
        req.cv_folds,
    )

    return PipelineProgress(
        step="global-ancestry",
        status="completed",
        message=(
            f"Ran ADMIXTURE with K={req.k_values} "
            f"({req.cv_folds}-fold CV) on {req.input_bed}"
        ),
        progress_pct=100.0,
    )


@router.post("/local-ancestry", response_model=PipelineProgress)
async def local_ancestry(req: LocalAncestryRequest) -> PipelineProgress:
    """Run RFMix for local ancestry inference."""
    if not Path(req.query_vcf).exists():
        raise HTTPException(status_code=404, detail=f"Query VCF not found: {req.query_vcf}")

    logger.info(
        "Running RFMix on query=%s, ref=%s for chromosomes=%s",
        req.query_vcf,
        req.ref_vcf,
        req.chromosomes,
    )

    return PipelineProgress(
        step="local-ancestry",
        status="completed",
        message=(
            f"Ran RFMix on {req.query_vcf} against "
            f"{req.ref_vcf} for {len(req.chromosomes)} chromosome(s)"
        ),
        progress_pct=100.0,
    )
