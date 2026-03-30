"""Consumer genotype analysis routes — upload, ancestry, health risk."""

import asyncio
import logging
import pickle
import time
import uuid
from pathlib import Path

import numpy as np
from fastapi import APIRouter, HTTPException, UploadFile, File
from pydantic import BaseModel

from sidecar.tools.genotype_parser import parse_genotype_file
from sidecar.tools.ancestry_calculator import estimate_ancestry
from sidecar.tools.pca_projection import project_onto_pca
from sidecar.tools.health_risk import assess_health_risk

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/consumer", tags=["consumer"])

# === Reference data (loaded at startup) ===
_ref_data = None

QPADM_PROPORTIONS = {
    'PJL':     (0.387, 0.310, 0.303),
    'GIH':     (0.397, 0.274, 0.329),
    'STU':     (0.400, 0.166, 0.434),
    'ITU':     (0.420, 0.176, 0.404),
    'BEB':     (0.215, 0.206, 0.579),
    'Balochi': (0.609, 0.379, 0.012),
    'Kalash':  (0.438, 0.459, 0.103),
    'Pathan':  (0.424, 0.448, 0.128),
    'Brahui':  (0.640, 0.367, 0.000),
    'Sindhi':  (0.472, 0.364, 0.163),
}

DATA_DIR = Path(__file__).parent.parent / "data"
CACHE_FILE = DATA_DIR / "reference_cache.npz"
IDX_FILE = DATA_DIR / "reference_cache_rsid_idx.pkl"
UPLOAD_DIR = DATA_DIR / "uploads"

MAX_UPLOAD_SIZE = 100 * 1024 * 1024  # 100 MB


def load_reference_data():
    """Load pre-computed reference data. Called at startup."""
    global _ref_data
    if not CACHE_FILE.exists():
        logger.error(f"Reference cache not found: {CACHE_FILE}")
        return

    logger.info("Loading reference cache...")
    t0 = time.time()

    data = np.load(str(CACHE_FILE), allow_pickle=True)
    with open(str(IDX_FILE), 'rb') as f:
        rsid_to_idx = pickle.load(f)

    _ref_data = {
        'rsids': data['rsids'].tolist(),
        'refs': data['refs'].tolist(),
        'alts': data['alts'].tolist(),
        'source_freqs': data['source_freqs'],
        'rsid_to_idx': rsid_to_idx,
        'pca_means': data['pca_means'],
        'pca_stds': data['pca_stds'],
        'pca_loadings': data['pca_loadings'],
        'pca_eigenvalues': data['pca_eigenvalues'],
        'pca_valid_snp_indices': data['pca_valid_snp_indices'],
        'pca_ref_coords': data['pca_ref_coords'],
        'pca_ref_pops': data['pca_ref_pops'],
    }

    elapsed = time.time() - t0
    logger.info(f"Reference cache loaded: {len(rsid_to_idx):,} SNPs in {elapsed:.1f}s")


def _ensure_ref():
    if _ref_data is None:
        load_reference_data()
    if _ref_data is None:
        raise HTTPException(500, "Reference data not loaded")
    return _ref_data


# === Response models ===

class AnalysisResult(BaseModel):
    session_id: str
    ancestry: dict
    pca: dict
    health: dict
    metadata: dict
    processing_time_ms: int


# === CPU-bound analysis (runs in thread to avoid blocking event loop) ===

def _run_analysis(file_path: str, ref: dict, qpadm_props: dict) -> tuple:
    """Run the full analysis pipeline synchronously. Called via asyncio.to_thread()."""
    # Step 1: Parse (returns genotypes dict to avoid double-parsing)
    matched_indices, dosages, parse_meta, genotypes = parse_genotype_file(
        file_path, ref['rsids'], ref['refs'], ref['alts'], ref['rsid_to_idx']
    )

    if len(matched_indices) < 1000:
        raise ValueError(
            f"Too few matching SNPs ({len(matched_indices)}). "
            "Please upload a 23andMe or AncestryDNA raw data file."
        )

    # Step 2: Estimate ancestry
    ancestry = estimate_ancestry(
        dosages, matched_indices,
        ref['source_freqs'],
        qpadm_props=qpadm_props,
    )

    # Step 3: PCA projection
    pca = project_onto_pca(
        dosages, matched_indices,
        ref['pca_means'], ref['pca_stds'],
        ref['pca_loadings'], ref['pca_valid_snp_indices'],
        ref['pca_ref_coords'], ref['pca_ref_pops'],
    )

    # Step 4: Health risk (uses raw genotypes dict — no re-parsing needed)
    health = assess_health_risk(
        genotypes, ancestry,
        source_freqs=ref['source_freqs'],
        rsid_to_idx=ref['rsid_to_idx'],
        rsids=ref['rsids'],
        refs=ref['refs'],
        alts=ref['alts'],
    )

    return ancestry, pca, health, parse_meta


# === Routes ===

@router.post("/analyze")
async def analyze_genotype(file: UploadFile = File(...)) -> AnalysisResult:
    """Full analysis pipeline: parse -> ancestry -> PCA -> health risk."""
    ref = _ensure_ref()
    t0 = time.time()

    # Read and validate upload size
    content = await file.read()
    if len(content) > MAX_UPLOAD_SIZE:
        raise HTTPException(
            413,
            f"File too large ({len(content)} bytes). Maximum: {MAX_UPLOAD_SIZE} bytes"
        )

    # Save uploaded file with safe session ID (UUID, not user filename)
    session_id = str(uuid.uuid4())
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    upload_path = UPLOAD_DIR / f"{session_id}.txt"
    upload_path.write_bytes(content)
    logger.info(f"Saved upload: {upload_path} ({len(content)} bytes)")

    # Run CPU-bound analysis in a thread to avoid blocking the event loop
    try:
        ancestry, pca, health, parse_meta = await asyncio.to_thread(
            _run_analysis, str(upload_path), ref, QPADM_PROPORTIONS
        )
    except ValueError as e:
        raise HTTPException(400, str(e))

    elapsed_ms = int((time.time() - t0) * 1000)

    return AnalysisResult(
        session_id=session_id,
        ancestry=ancestry,
        pca=pca,
        health=health,
        metadata={
            **parse_meta,
            'file_size_bytes': len(content),
            'filename': file.filename,
        },
        processing_time_ms=elapsed_ms,
    )


@router.post("/analyze-file")
async def analyze_file(file_path: str) -> AnalysisResult:
    """Analyze a genotype file already on disk (for testing)."""
    ref = _ensure_ref()
    t0 = time.time()

    # Validate path is within allowed directory (prevent path traversal)
    resolved = Path(file_path).resolve()
    allowed = DATA_DIR.resolve()
    if not str(resolved).startswith(str(allowed) + "/") and resolved != allowed:
        raise HTTPException(403, "Access denied: path outside data directory")

    if not resolved.exists():
        raise HTTPException(404, f"File not found: {file_path}")

    try:
        ancestry, pca, health, parse_meta = await asyncio.to_thread(
            _run_analysis, str(resolved), ref, QPADM_PROPORTIONS
        )
    except ValueError as e:
        raise HTTPException(400, str(e))

    elapsed_ms = int((time.time() - t0) * 1000)

    return AnalysisResult(
        session_id=resolved.stem,
        ancestry=ancestry,
        pca=pca,
        health=health,
        metadata=parse_meta,
        processing_time_ms=elapsed_ms,
    )


@router.get("/health-variants")
async def get_health_variants():
    """Return the full health variant database."""
    from sidecar.tools.health_risk import load_health_database
    return load_health_database()


@router.get("/reference-populations")
async def get_reference_populations():
    """Return qpAdm ancestry proportions for all reference populations."""
    return {
        'proportions': {
            pop: {'ivc': p[0], 'steppe': p[1], 'aasi': p[2]}
            for pop, p in QPADM_PROPORTIONS.items()
        }
    }
