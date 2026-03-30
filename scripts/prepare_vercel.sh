#!/bin/bash
# Prepare data files for Vercel deployment.
# Run this before `vercel deploy` to copy large reference data.
set -e

cd "$(dirname "$0")/.."

echo "Copying JSON data files..."
mkdir -p api/_data api/consumer/_ref
cp results/samples_data.json results/pca_data.json results/admixture_data.json api/_data/
cp python/sidecar/data/health_variants.json api/_data/

echo "Copying reference cache (111 MB)..."
cp python/sidecar/data/reference_cache.npz api/consumer/_ref/
cp python/sidecar/data/reference_cache_rsid_idx.pkl api/consumer/_ref/

echo "Done. Run: vercel deploy --prod"
