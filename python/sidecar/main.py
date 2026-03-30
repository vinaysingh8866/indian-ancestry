"""Indian Ancestry Ancestry Deconvolution Tool — Python Sidecar.

FastAPI application that wraps bioinformatics CLI tools
(bcftools, plink2, ADMIXTURE, Eagle, RFMix) and exposes them
as HTTP endpoints consumed by the Rust backend.
"""

from __future__ import annotations

import asyncio
import logging
import shutil

from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from sidecar.routes.pipeline import router as pipeline_router
from sidecar.routes.tools import router as tools_router
from sidecar.routes.consumer import router as consumer_router, load_reference_data

logger = logging.getLogger("sidecar")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

# Bioinformatics tools we expect to be installed
REQUIRED_TOOLS: list[str] = [
    "bcftools",
    "plink2",
    "admixture",
    "eagle",
    "rfmix",
]


async def _check_tool(name: str) -> tuple[str, bool]:
    """Return (tool_name, is_available) for a given CLI tool."""
    path = shutil.which(name)
    if path is not None:
        return name, True

    # Some tools might be available but not on PATH — try running them.
    try:
        proc = await asyncio.create_subprocess_exec(
            name, "--version",
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL,
        )
        await proc.wait()
        return name, True
    except FileNotFoundError:
        return name, False


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Application startup / shutdown lifecycle."""
    logger.info("Indian Ancestry Ancestry Sidecar starting up...")

    results = await asyncio.gather(*[_check_tool(t) for t in REQUIRED_TOOLS])
    for tool_name, available in results:
        status = "FOUND" if available else "MISSING"
        logger.info("  %-12s %s", tool_name, status)

    missing = [name for name, ok in results if not ok]
    if missing:
        logger.warning(
            "Missing tools: %s — some pipeline steps will fail.",
            ", ".join(missing),
        )
    else:
        logger.info("All bioinformatics tools available.")

    # Load reference data for consumer ancestry analysis
    logger.info("Loading ancestry reference data...")
    try:
        load_reference_data()
        logger.info("Reference data loaded successfully.")
    except Exception as e:
        logger.warning("Failed to load reference data: %s (consumer routes will fail)", e)

    yield  # application runs

    logger.info("Indian Ancestry Ancestry Sidecar shutting down.")


app = FastAPI(
    title="Indian Ancestry Ancestry Sidecar",
    version="0.1.0",
    description="Python sidecar for the Indian Ancestry Ancestry Deconvolution Tool",
    lifespan=lifespan,
)

# ---------------------------------------------------------------------------
# CORS — allow the Rust backend and frontend to talk to us
# ---------------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------
app.include_router(pipeline_router)
app.include_router(tools_router)
app.include_router(consumer_router)


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------
@app.get("/health")
async def health() -> dict[str, str]:
    """Simple liveness probe."""
    return {"status": "ok", "service": "ancestry-sidecar"}


# ---------------------------------------------------------------------------
# Entrypoint (for `python -m sidecar.main`)
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "sidecar.main:app",
        host="0.0.0.0",
        port=8001,
        reload=True,
    )
