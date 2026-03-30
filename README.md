# Indian Ancestry Deconvolution

Local ancestry inference for Indian genomes. Deconvolves three ancestral components across the genome:

- **Steppe** — Indo-European pastoralist ancestry (Sintashta-related)
- **IVC** — Indus Valley Civilisation / Indus Periphery ancestry
- **AASI** — Ancient Ancestral South Indian (Andamanese-related)

Uses qpAdm-calibrated ADMIXTURE results from 1000 Genomes + HGDP populations (853 samples, 13 populations including PJL, GIH, STU, ITU, BEB, Balochi, Brahui, Kalash, Pathan, Sindhi, and reference populations).

Live demo: https://dna-ancestry.vercel.app

## What it does

- Browse 853 samples with per-individual Steppe/IVC/AASI proportions
- ADMIXTURE analysis (K=2 through K=8) with interactive bar plots
- PCA visualization (10 components) with population clustering
- Population comparison across 13 South/Central Asian groups
- Chromosome painting (local ancestry segments per chromosome)
- Upload your own 23andMe/AncestryDNA raw data for ancestry + health variant analysis

## Architecture

```
frontend/          React 19 + TypeScript + Tailwind CSS + Vite
crates/            Rust workspace (Axum API server, pipeline orchestrator, core algorithms)
python/            Python sidecar (FastAPI — genotype parsing, ancestry estimation, health risk)
api/               Vercel serverless functions (Python) for cloud deployment
scripts/           Data download, QC, ADMIXTURE, qpAdm, reference precomputation
docker/            Docker Compose setup for local pipeline execution
```

The Rust backend handles the API and pipeline orchestration. The Python sidecar does the heavy compute (ADMIXTURE, PCA projection, genotype parsing). The frontend talks to whichever backend is running.

For the Vercel deployment, the Rust server is replaced by lightweight Python serverless functions that serve pre-computed JSON. The consumer upload endpoint uses numpy/scipy for real-time ancestry estimation.

## Local development

### Prerequisites

- Node.js 18+
- Rust 1.75+ (for the API server)
- Python 3.11+ (for the compute sidecar)
- Bioinformatics tools (optional, for running the pipeline): `bcftools`, `plink2`, `eagle`, `rfmix`, `admixture`

### Frontend only (uses Vercel API)

```bash
cd frontend
npm install
npm run dev
```

Edit `vite.config.ts` proxy to point `/api` at `https://dna-ancestry.vercel.app/api` if you want to use the live backend.

### Full local stack

```bash
# 1. Install Python dependencies
cd python
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# 2. Start the Python sidecar
uvicorn sidecar.main:app --port 8001

# 3. Build and run the Rust server (in another terminal)
cargo run --release -p ancestry-server

# 4. Start the frontend (in another terminal)
cd frontend
npm install
npm run dev
```

The frontend dev server proxies `/api` to the Rust server (port 3001) and `/api/consumer` to the Python sidecar (port 8001).

### Docker

```bash
cd docker
docker compose up
```

This builds everything and exposes the API on port 3001 and sidecar on port 8001.

## Running the pipeline

The pipeline downloads 1000 Genomes data and runs QC, phasing, global ancestry (ADMIXTURE), and local ancestry (RFMix). It requires bioinformatics tools installed locally or via Docker.

```bash
# Download initial data
bash scripts/download_data.sh

# Or run the full pipeline from the web UI at http://localhost:5173/pipeline
```

## Deploying to Vercel

The project deploys as a static React site + Python serverless functions.

```bash
# Copy pre-computed data into the api/ directory
bash scripts/prepare_vercel.sh

# Deploy
npx vercel --prod
```

Pre-computed JSON files in `api/_data/` (samples, PCA, ADMIXTURE results) are committed to the repo. The consumer upload feature needs reference data (~111MB) that is generated locally and copied by the prepare script.

## Data sources

- [1000 Genomes Phase 3](https://www.internationalgenome.org/) — South Asian populations (GIH, ITU, STU, BEB, PJL)
- [HGDP](https://www.hagsc.org/hgdp/) — Central/South Asian populations (Balochi, Brahui, Kalash, Pathan, Sindhi, Makrani)
- [Allen Ancient DNA Resource (AADR)](https://reich.hms.harvard.edu/allen-ancient-dna-resource-aadr-downloadable-genotypes-present-day-and-ancient-dna-data) — Ancient reference samples for qpAdm modeling
- qpAdm Model C: Indus_Periphery (IVC) + Sintashta (Steppe) + Andamanese (AASI) as source populations

## Project structure

```
crates/
  ancestry-core/       Core algorithms: HMM, PCA, admixture, selection scan
  ancestry-pipeline/   Pipeline orchestrator (download, QC, phase, ancestry)
  ancestry-server/     Axum HTTP server + WebSocket
frontend/
  src/routes/          Page components (Dashboard, Samples, PCA, ADMIXTURE, Upload, etc.)
  src/components/      Shared components (sidebar, chromosome painting, charts)
  src/hooks/           React Query hooks for API calls
  src/lib/             API client, types, constants
python/
  sidecar/
    tools/             Genotype parser, ancestry calculator, PCA projection, health risk
    routes/            FastAPI route handlers
    utils/             VCF utilities, data conversion
api/
  _data/               Pre-computed JSON (committed, ~1.8MB)
  _lib/                Shared serverless utilities
  consumer/            Upload + analyze serverless function
  samples/             Sample data serverless functions
scripts/
  download_data.sh     Download 1000 Genomes data
  download_hgdp_subset.sh  Download HGDP data
  precompute_reference.py  Build reference cache for consumer uploads
  prepare_vercel.sh    Copy data files for Vercel deployment
```

## License

MIT
