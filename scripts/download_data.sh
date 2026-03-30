#!/bin/bash
# Download 1000 Genomes Phase 3 data for Indian populations
set -euo pipefail

DATA_DIR="${1:-./data}"
mkdir -p "$DATA_DIR"

echo "=== Indian Ancestry Deconvolution ==="
echo "=== Downloading 1000 Genomes Indian Population Data ==="
echo ""

# Use HTTP mirror (faster and more reliable than FTP)
BASE_URL="https://ftp.1000genomes.ebi.ac.uk/vol1/ftp/release/20130502"

# Prefer wget, fall back to curl
download() {
    local url="$1"
    local output="$2"
    if command -v wget &> /dev/null; then
        wget -q --show-progress -O "$output" "$url"
    else
        curl -L --progress-bar -o "$output" "$url"
    fi
}

# ─────────────────────────────────────────────
# Step 1: Download sample panel file
# ─────────────────────────────────────────────
echo "[1/4] Downloading sample panel..."
download "$BASE_URL/integrated_call_samples_v3.20130502.ALL.panel" \
    "$DATA_DIR/integrated_call_samples_v3.20130502.ALL.panel"

# ─────────────────────────────────────────────
# Step 2: Extract Indian sample IDs
# ─────────────────────────────────────────────
# GIH: Gujarati Indians in Houston (103 samples)
# ITU: Indian Telugu in the UK (102 samples)
# STU: Sri Lankan Tamil in the UK (102 samples)
# BEB: Bengali in Bangladesh (86 samples)
# PJL: Punjabi in Lahore (96 samples)
echo "[2/4] Extracting Indian sample IDs..."
> "$DATA_DIR/indian_samples.txt"  # clear file
for POP in GIH ITU STU BEB PJL; do
    grep -w "$POP" "$DATA_DIR/integrated_call_samples_v3.20130502.ALL.panel" | \
        cut -f1 >> "$DATA_DIR/indian_samples.txt"
done
SAMPLE_COUNT=$(wc -l < "$DATA_DIR/indian_samples.txt" | tr -d ' ')
echo "  Found $SAMPLE_COUNT Indian samples"

# ─────────────────────────────────────────────
# Step 3: Download chromosome 22 VCF (~200MB)
# ─────────────────────────────────────────────
CHR22_FILE="ALL.chr22.phase3_shapeit2_mvncall_integrated_v5b.20130502.genotypes.vcf.gz"
if [ -f "$DATA_DIR/$CHR22_FILE" ]; then
    echo "[3/4] Chromosome 22 VCF already downloaded, skipping."
else
    echo "[3/4] Downloading chromosome 22 VCF (~200MB)..."
    download "$BASE_URL/$CHR22_FILE" "$DATA_DIR/$CHR22_FILE"
fi

# Download index
if [ ! -f "$DATA_DIR/${CHR22_FILE}.tbi" ]; then
    echo "  Downloading index..."
    download "$BASE_URL/${CHR22_FILE}.tbi" "$DATA_DIR/${CHR22_FILE}.tbi"
fi

# ─────────────────────────────────────────────
# Step 4: Filter to Indian samples only
# ─────────────────────────────────────────────
echo "[4/4] Filtering to Indian samples..."
if command -v bcftools &> /dev/null; then
    if [ -f "$DATA_DIR/indian_chr22.vcf.gz" ]; then
        echo "  Filtered VCF already exists, skipping."
    else
        bcftools view -S "$DATA_DIR/indian_samples.txt" \
            "$DATA_DIR/$CHR22_FILE" \
            -Oz -o "$DATA_DIR/indian_chr22.vcf.gz"
        bcftools index -t "$DATA_DIR/indian_chr22.vcf.gz"
        echo "  Filtered Indian VCF: $DATA_DIR/indian_chr22.vcf.gz"
    fi

    # Print summary stats
    echo ""
    echo "=== Summary ==="
    VARIANTS=$(bcftools view -H "$DATA_DIR/indian_chr22.vcf.gz" 2>/dev/null | wc -l | tr -d ' ')
    echo "  Samples:  $SAMPLE_COUNT"
    echo "  Variants: $VARIANTS (chr22)"
    echo "  File:     $DATA_DIR/indian_chr22.vcf.gz"
else
    echo "  WARNING: bcftools not found. Install with: brew install bcftools"
    echo "  Skipping filtering step. Full VCF available at: $DATA_DIR/$CHR22_FILE"
fi

echo ""
echo "=== Download complete ==="
echo ""
echo "Next steps:"
echo "  1. Run the pipeline from the web UI"
echo "  2. Or manually inspect: bcftools stats $DATA_DIR/indian_chr22.vcf.gz"
