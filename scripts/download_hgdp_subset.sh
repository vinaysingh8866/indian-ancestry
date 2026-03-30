#!/bin/bash
# Download HGDP+1KG subset: IVC proxies + Native American populations
# Streams per-chromosome BCFs and extracts only target samples (~316 samples)
#
# Target populations:
#   IVC/Iranian proxies: Balochi(24), Brahui(25), Makrani(25), Sindhi(24), Kalash(23), Pathan(24)
#   Native American:     PEL(122), Pima(14), Maya(21), Karitiana(12), Surui(8)
#
# Source: gnomAD HGDP+1KG phased haplotypes v2

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
BASE_DIR="$SCRIPT_DIR/.."
DATA_DIR="$BASE_DIR/data/hgdp_subset"
SAMPLES_FILE="$DATA_DIR/target_samples.txt"
POP_FILE="$DATA_DIR/sample_populations.txt"
METADATA="/tmp/hgdp_meta.tsv"

BASE_URL="https://storage.googleapis.com/gcp-public-data--gnomad/resources/hgdp_1kg/phased_haplotypes_v2"

mkdir -p "$DATA_DIR"

# --- Step 1: Download metadata if needed ---
if [ ! -f "$METADATA" ]; then
    echo "=== Downloading HGDP+1KG metadata ==="
    curl -s "https://storage.googleapis.com/gcp-public-data--gnomad/release/3.1/secondary_analyses/hgdp_1kg_v2/metadata_and_qc/gnomad_meta_updated.tsv" > "$METADATA"
fi

# --- Step 2: Create sample list and population mapping ---
echo "=== Creating sample lists ==="

# Target populations (lowercase as in metadata)
POPS="balochi brahui makrani sindhi kalash pathan pel pima maya karitiana surui"

# Extract sample IDs and build population mapping using awk
> "$SAMPLES_FILE"
> "$POP_FILE"

awk -F'\t' '
NR>1 {
    pop = $39
    id = $2
    if (pop == "balochi") { label = "Balochi" }
    else if (pop == "brahui") { label = "Brahui" }
    else if (pop == "makrani") { label = "Makrani" }
    else if (pop == "sindhi") { label = "Sindhi" }
    else if (pop == "kalash") { label = "Kalash" }
    else if (pop == "pathan") { label = "Pathan" }
    else if (pop == "pel") { label = "PEL" }
    else if (pop == "pima") { label = "Pima" }
    else if (pop == "maya") { label = "Maya" }
    else if (pop == "karitiana") { label = "Karitiana" }
    else if (pop == "surui") { label = "Surui" }
    else { next }
    print id >> "'"$SAMPLES_FILE"'"
    print id "\t" label >> "'"$POP_FILE"'"
}' "$METADATA"

# Get the actual VCF sample names to filter against
echo "=== Checking sample names in VCF ==="
bcftools query -l "${BASE_URL}/hgdp1kgp_chr22.filtered.SNV_INDEL.phased.shapeit5.bcf" 2>/dev/null > /tmp/vcf_samples.txt

# Keep only samples that exist in the VCF
comm -12 <(sort "$SAMPLES_FILE") <(sort /tmp/vcf_samples.txt) > "${SAMPLES_FILE}.matched"
mv "${SAMPLES_FILE}.matched" "$SAMPLES_FILE"

N_SAMPLES=$(wc -l < "$SAMPLES_FILE")
echo "  $N_SAMPLES samples to extract"

# Filter population file to matched samples only
awk -F'\t' 'NR==FNR {ok[$1]=1; next} $1 in ok' "$SAMPLES_FILE" "$POP_FILE" > "${POP_FILE}.tmp"
mv "${POP_FILE}.tmp" "$POP_FILE"

echo "  Population breakdown:"
awk -F'\t' '{print $2}' "$POP_FILE" | sort | uniq -c | sort -rn

# --- Step 3: Download and filter each chromosome ---
echo ""
echo "=== Downloading and filtering chromosomes ==="

for chr in $(seq 1 22); do
    OUTFILE="$DATA_DIR/chr${chr}_subset.vcf.gz"
    if [ -f "$OUTFILE" ]; then
        echo "  chr${chr}: already exists, skipping"
        continue
    fi

    echo -n "  chr${chr}: streaming + filtering..."
    bcftools view \
        "${BASE_URL}/hgdp1kgp_chr${chr}.filtered.SNV_INDEL.phased.shapeit5.bcf" \
        --samples-file "$SAMPLES_FILE" \
        --force-samples \
        --min-ac 1 \
        --types snps \
        -Oz -o "$OUTFILE" \
        --threads 4 2>/dev/null

    bcftools index "$OUTFILE" 2>/dev/null
    N_VARS=$(bcftools view -H "$OUTFILE" 2>/dev/null | wc -l | tr -d ' ')
    SIZE=$(du -h "$OUTFILE" | cut -f1)
    echo " $N_VARS variants, $SIZE"
done

# --- Step 4: Merge all chromosomes ---
echo ""
echo "=== Merging all chromosomes ==="
ls "$DATA_DIR"/chr*_subset.vcf.gz > "$DATA_DIR/merge_list.txt"
bcftools concat \
    --file-list "$DATA_DIR/merge_list.txt" \
    --naive-force \
    -Oz -o "$DATA_DIR/all_chr_hgdp_subset.vcf.gz" \
    --threads 4 2>/dev/null

bcftools index "$DATA_DIR/all_chr_hgdp_subset.vcf.gz" 2>/dev/null

echo "=== Done ==="
echo "Output: $DATA_DIR/all_chr_hgdp_subset.vcf.gz"
echo "Samples: $N_SAMPLES"
echo "Populations file: $POP_FILE"
du -sh "$DATA_DIR/all_chr_hgdp_subset.vcf.gz"
