"""Low-level tool route handlers.

Thin HTTP wrappers around bioinformatics CLI tools (bcftools, plink2)
so the Rust backend can invoke them without shelling out directly.
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from sidecar.tools.bcftools import run_bcftools
from sidecar.tools.plink import run_plink

logger = logging.getLogger("sidecar.tools")

router = APIRouter(prefix="/tools", tags=["tools"])


# ---------------------------------------------------------------------------
# Request / response models
# ---------------------------------------------------------------------------

class ToolRequest(BaseModel):
    args: list[str] = Field(..., description="Command-line arguments")
    cwd: str = Field(default=".", description="Working directory for the command")


class ToolResponse(BaseModel):
    stdout: str
    stderr: str
    return_code: int


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post("/bcftools", response_model=ToolResponse)
async def bcftools_endpoint(req: ToolRequest) -> ToolResponse:
    """Run an arbitrary bcftools command."""
    logger.info("bcftools %s (cwd=%s)", " ".join(req.args), req.cwd)
    try:
        stdout, stderr, rc = await run_bcftools(req.args, req.cwd)
        return ToolResponse(stdout=stdout, stderr=stderr, return_code=rc)
    except FileNotFoundError:
        raise HTTPException(
            status_code=500,
            detail="bcftools is not installed or not on PATH",
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/plink", response_model=ToolResponse)
async def plink_endpoint(req: ToolRequest) -> ToolResponse:
    """Run an arbitrary plink2 command."""
    logger.info("plink2 %s (cwd=%s)", " ".join(req.args), req.cwd)
    try:
        stdout, stderr, rc = await run_plink(req.args, req.cwd)
        return ToolResponse(stdout=stdout, stderr=stderr, return_code=rc)
    except FileNotFoundError:
        raise HTTPException(
            status_code=500,
            detail="plink2 is not installed or not on PATH",
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
