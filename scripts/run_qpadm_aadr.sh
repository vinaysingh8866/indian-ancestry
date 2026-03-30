#!/bin/bash
# Run qpAdm on AADR-only subset (no batch effect)
# Tests multiple models for South Asian ancestry decomposition

set -e
QPADM="/Users/vinaysingh/miniconda3/bin/qpAdm"
DIR="results/qpadm_aadr"
cd /Users/vinaysingh/Desktop/sci/DNA

# Target populations to model
TARGETS="PJL GIH STU ITU BEB Balochi Kalash Pathan Brahui Sindhi Swat_IA RoopkundA"

echo "=============================================="
echo "MODEL A: 3-way distal (Iran_N + Sintashta + Andamanese)"
echo "=============================================="

for TARGET in $TARGETS; do
    echo "--- qpAdm: $TARGET = Iran_N + Sintashta + Andamanese ---"

    # Left populations (target + sources)
    cat > $DIR/modelA_${TARGET}.left <<EOF
$TARGET
Iran_N
Sintashta
Andamanese
EOF

    # Right populations (outgroups)
    cat > $DIR/modelA_${TARGET}.right <<EOF
Mbuti
Papuan
Han
Yoruba
French
EOF

    # Parameter file
    cat > $DIR/modelA_${TARGET}.par <<EOF
genotypename: $DIR/subset.geno
snpname: $DIR/subset.snp
indivname: $DIR/subset.ind
popleft: $DIR/modelA_${TARGET}.left
popright: $DIR/modelA_${TARGET}.right
details: YES
allsnps: YES
inbreed: NO
EOF

    $QPADM -p $DIR/modelA_${TARGET}.par > $DIR/modelA_${TARGET}.log 2>&1 || true

    # Extract key results
    echo "  Result:"
    grep "best coefficients" $DIR/modelA_${TARGET}.log 2>/dev/null || echo "  (no result)"
    grep "std. errors" $DIR/modelA_${TARGET}.log 2>/dev/null || true
    grep "chisq\|tail prob" $DIR/modelA_${TARGET}.log 2>/dev/null | tail -1 || true
    echo ""
done

echo ""
echo "=============================================="
echo "MODEL B: 2-way proximal (Indus_Periphery + Sintashta)"
echo "=============================================="

for TARGET in $TARGETS; do
    # Skip ancient targets for this model
    if [ "$TARGET" = "Swat_IA" ] || [ "$TARGET" = "RoopkundA" ]; then
        continue
    fi

    echo "--- qpAdm: $TARGET = Indus_Periphery + Sintashta ---"

    cat > $DIR/modelB_${TARGET}.left <<EOF
$TARGET
Indus_Periphery
Sintashta
EOF

    cat > $DIR/modelB_${TARGET}.right <<EOF
Mbuti
Papuan
Han
Yoruba
Iran_N
Andamanese
French
EOF

    cat > $DIR/modelB_${TARGET}.par <<EOF
genotypename: $DIR/subset.geno
snpname: $DIR/subset.snp
indivname: $DIR/subset.ind
popleft: $DIR/modelB_${TARGET}.left
popright: $DIR/modelB_${TARGET}.right
details: YES
allsnps: YES
inbreed: NO
EOF

    $QPADM -p $DIR/modelB_${TARGET}.par > $DIR/modelB_${TARGET}.log 2>&1 || true

    echo "  Result:"
    grep "best coefficients" $DIR/modelB_${TARGET}.log 2>/dev/null || echo "  (no result)"
    grep "std. errors" $DIR/modelB_${TARGET}.log 2>/dev/null || true
    grep "chisq\|tail prob" $DIR/modelB_${TARGET}.log 2>/dev/null | tail -1 || true
    echo ""
done

echo ""
echo "=============================================="
echo "MODEL C: 3-way proximal (Indus_Periphery + Sintashta + Andamanese)"
echo "=============================================="

for TARGET in $TARGETS; do
    echo "--- qpAdm: $TARGET = Indus_Periphery + Sintashta + Andamanese ---"

    cat > $DIR/modelC_${TARGET}.left <<EOF
$TARGET
Indus_Periphery
Sintashta
Andamanese
EOF

    cat > $DIR/modelC_${TARGET}.right <<EOF
Mbuti
Papuan
Han
Yoruba
Iran_N
French
EOF

    cat > $DIR/modelC_${TARGET}.par <<EOF
genotypename: $DIR/subset.geno
snpname: $DIR/subset.snp
indivname: $DIR/subset.ind
popleft: $DIR/modelC_${TARGET}.left
popright: $DIR/modelC_${TARGET}.right
details: YES
allsnps: YES
inbreed: NO
EOF

    $QPADM -p $DIR/modelC_${TARGET}.par > $DIR/modelC_${TARGET}.log 2>&1 || true

    echo "  Result:"
    grep "best coefficients" $DIR/modelC_${TARGET}.log 2>/dev/null || echo "  (no result)"
    grep "std. errors" $DIR/modelC_${TARGET}.log 2>/dev/null || true
    grep "chisq\|tail prob" $DIR/modelC_${TARGET}.log 2>/dev/null | tail -1 || true
    echo ""
done

echo "All models complete!"
