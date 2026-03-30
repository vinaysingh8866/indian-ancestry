#!/bin/bash
# Download 1000 Genomes Phase 3 — all 22 autosomes + reference populations
# Populations: 5 Indian (SAS) + CEU (EUR, ANI proxy) + CHB (EAS, East Asian component)
set -euo pipefail

DATA_DIR="${1:-./data}"
mkdir -p "$DATA_DIR"

echo "=============================================="
echo "  Indian Ancestry — Full Genome Download"
echo "  22 autosomes × ~690 samples"
echo "=============================================="
echo ""

BASE_URL="https://ftp.1000genomes.ebi.ac.uk/vol1/ftp/release/20130502"

# ── Download helper ──────────────────────────────
download() {
    local url="$1"
    local output="$2"
    if command -v wget &> /dev/null; then
        wget -q --show-progress -O "$output" "$url"
    else
        curl -L --progress-bar -o "$output" "$url"
    fi
}

# ── Step 1: Sample panel ─────────────────────────
PANEL="$DATA_DIR/integrated_call_samples_v3.20130502.ALL.panel"
if [ ! -f "$PANEL" ]; then
    echo "[1/4] Downloading sample panel..."
    download "$BASE_URL/integrated_call_samples_v3.20130502.ALL.panel" "$PANEL"
else
    echo "[1/4] Sample panel already exists."
fi

# ── Step 2: Extract sample IDs ───────────────────
# Indian populations (SAS)
#   GIH: Gujarati Indians in Houston (103)
#   ITU: Indian Telugu in the UK (102)
#   STU: Sri Lankan Tamil in the UK (102)
#   BEB: Bengali in Bangladesh (86)
#   PJL: Punjabi in Lahore (96)
# Reference populations
#   CEU: Utah European (99) — ANI/Steppe proxy
#   CHB: Han Chinese Beijing (103) — East Asian component
SAMPLE_FILE="$DATA_DIR/target_samples.txt"
POP_FILE="$DATA_DIR/sample_populations_full.txt"

echo "[2/4] Extracting sample IDs for 7 populations..."
> "$SAMPLE_FILE"
> "$POP_FILE"

for POP in GIH ITU STU BEB PJL CEU CHB; do
    COUNT=0
    while IFS=$'\t' read -r SAMPLE REST; do
        echo "$SAMPLE" >> "$SAMPLE_FILE"
        echo -e "${SAMPLE}\t${POP}" >> "$POP_FILE"
        COUNT=$((COUNT + 1))
    done < <(grep -w "$POP" "$PANEL")
    echo "  $POP: $COUNT samples"
done

TOTAL=$(wc -l < "$SAMPLE_FILE" | tr -d ' ')
echo "  Total: $TOTAL samples"
echo ""

# ── Step 3: Download & filter all chromosomes ────
echo "[3/4] Downloading and filtering 22 chromosomes..."
echo "  (Each chromosome: download full VCF → filter to $TOTAL samples → delete full VCF)"
echo ""

if ! command -v bcftools &> /dev/null; then
    echo "ERROR: bcftools is required. Install with: brew install bcftools"
    exit 1
fi

TOTAL_VARIANTS=0

for CHR in $(seq 1 22); do
    OUTFILE="$DATA_DIR/chr${CHR}_filtered.vcf.gz"

    # Skip if already filtered
    if [ -f "$OUTFILE" ]; then
        echo "  chr${CHR}: already filtered, skipping."
        V=$(bcftools view -H "$OUTFILE" 2>/dev/null | wc -l | tr -d ' ')
        TOTAL_VARIANTS=$((TOTAL_VARIANTS + V))
        continue
    fi

    # Full VCF filename
    FULL_VCF="ALL.chr${CHR}.phase3_shapeit2_mvncall_integrated_v5b.20130502.genotypes.vcf.gz"
    FULL_PATH="$DATA_DIR/$FULL_VCF"

    # Download if needed
    if [ ! -f "$FULL_PATH" ]; then
        SIZE_HINT=""
        case $CHR in
            1)  SIZE_HINT="~1.2GB" ;; 2)  SIZE_HINT="~1.1GB" ;; 3)  SIZE_HINT="~900MB" ;;
            4)  SIZE_HINT="~900MB" ;; 5)  SIZE_HINT="~850MB" ;; 6)  SIZE_HINT="~850MB" ;;
            7)  SIZE_HINT="~750MB" ;; 8)  SIZE_HINT="~700MB" ;; 9)  SIZE_HINT="~600MB" ;;
            10) SIZE_HINT="~650MB" ;; 11) SIZE_HINT="~650MB" ;; 12) SIZE_HINT="~620MB" ;;
            13) SIZE_HINT="~470MB" ;; 14) SIZE_HINT="~430MB" ;; 15) SIZE_HINT="~400MB" ;;
            16) SIZE_HINT="~430MB" ;; 17) SIZE_HINT="~380MB" ;; 18) SIZE_HINT="~370MB" ;;
            19) SIZE_HINT="~310MB" ;; 20) SIZE_HINT="~300MB" ;; 21) SIZE_HINT="~190MB" ;;
            22) SIZE_HINT="~180MB" ;;
        esac
        echo "  chr${CHR}: downloading ${SIZE_HINT}..."
        download "$BASE_URL/$FULL_VCF" "$FULL_PATH"

        # Also get index
        if [ ! -f "${FULL_PATH}.tbi" ]; then
            download "$BASE_URL/${FULL_VCF}.tbi" "${FULL_PATH}.tbi"
        fi
    fi

    # Filter to target samples
    echo "  chr${CHR}: filtering to $TOTAL samples..."
    bcftools view -S "$SAMPLE_FILE" "$FULL_PATH" -Oz -o "$OUTFILE" --threads 4
    bcftools index -t "$OUTFILE"

    # Count variants
    V=$(bcftools view -H "$OUTFILE" 2>/dev/null | wc -l | tr -d ' ')
    TOTAL_VARIANTS=$((TOTAL_VARIANTS + V))
    echo "  chr${CHR}: $V variants ✓"

    # Remove full VCF to save disk space (keeps filtered version)
    echo "  chr${CHR}: removing full VCF to save space..."
    rm -f "$FULL_PATH" "${FULL_PATH}.tbi"
    echo ""
done

# ── Step 4: Merge all chromosomes ────────────────
echo "[4/4] Creating merged file list..."
MERGE_LIST="$DATA_DIR/chr_files.txt"
> "$MERGE_LIST"
for CHR in $(seq 1 22); do
    echo "$DATA_DIR/chr${CHR}_filtered.vcf.gz" >> "$MERGE_LIST"
done

# Concatenate all chromosomes
MERGED="$DATA_DIR/all_chr_filtered.vcf.gz"
if [ ! -f "$MERGED" ]; then
    echo "  Concatenating 22 chromosomes..."
    bcftools concat -f "$MERGE_LIST" -Oz -o "$MERGED" --threads 4
    bcftools index -t "$MERGED"
    echo "  Merged VCF: $MERGED"
else
    echo "  Merged VCF already exists."
fi

echo ""
echo "=============================================="
echo "  Download Complete"
echo "=============================================="
echo "  Samples:     $TOTAL (5 Indian + CEU + CHB)"
echo "  Chromosomes: 22 autosomes"
echo "  Variants:    ~$TOTAL_VARIANTS"
echo "  Merged file: $MERGED"
echo "  Sample map:  $POP_FILE"
echo ""
echo "  Disk usage:"
du -sh "$DATA_DIR"/*.vcf.gz 2>/dev/null | head -5
echo "  ..."
du -sh "$DATA_DIR"/ 2>/dev/null
echo ""
echo "  Next: run the full-genome QC + analysis pipeline"
echo "=============================================="
