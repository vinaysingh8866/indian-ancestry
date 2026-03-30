#!/usr/bin/env python3
"""Extract a subset of modern + ancient individuals from AADR v62.0 EIGENSTRAT.

Writes a smaller EIGENSTRAT dataset (.geno/.snp/.ind) for use with ADMIXTOOLS qpAdm.
All samples come from the same .geno file, eliminating platform batch effects.
"""

import math
import mmap
import os
import sys
import time

AADR_DIR = "data/aadr"
GENO_FILE = f"{AADR_DIR}/v62.0_1240k_public.geno"
SNP_FILE = f"{AADR_DIR}/v62.0_1240k_public.snp"
IND_FILE = f"{AADR_DIR}/v62.0_1240k_public.ind"
OUTPUT_DIR = "results/qpadm_aadr"
OUTPUT_PREFIX = f"{OUTPUT_DIR}/subset"

N_INDIVIDUALS = 17629
BYTES_PER_ROW = math.ceil(N_INDIVIDUALS / 4)  # 4408
HEADER_BYTES = BYTES_PER_ROW  # First row is header

# EIGENSTRAT 2-bit encoding: 0=hom_ref(2), 1=het(1), 2=hom_alt(0), 3=missing(9)
GENO_DECODE = {0: '2', 1: '1', 2: '0', 3: '9'}

# === POPULATION DEFINITIONS ===
# Modern South Asian (.DG = shotgun/WGS genotyped at 1240k sites)
MODERN_SA = {
    'PJL.DG': 'PJL',
    'GIH.DG': 'GIH',
    'STU.DG': 'STU',
    'ITU.DG': 'ITU',
    'BEB.DG': 'BEB',
    'Balochi.DG': 'Balochi',
    'Brahui.DG': 'Brahui',
    'Pathan.DG': 'Pathan',
    'Kalash.DG': 'Kalash',
    'Sindhi_Pakistan.DG': 'Sindhi',
    'Makrani.DG': 'Makrani',
    'Burusho.DG': 'Burusho',
    'Punjabi.DG': 'Punjabi',
    'Bengali.DG': 'Bengali',
    'Hazara.DG': 'Hazara',
    'Mala.DG': 'Mala',
    'Irula.DG': 'Irula',
    'Kapu.DG': 'Kapu',
}

# Modern outgroup references (.DG)
MODERN_REF = {
    'French.DG': 'French',
    'Yoruba.DG': 'Yoruba',
    'Han.DG': 'Han',
    'Mbuti.DG': 'Mbuti',
    'Papuan.DG': 'Papuan',
    'Onge.DG': 'Onge',
    'English.DG': 'English',
}

# Ancient populations (sources and outgroups for qpAdm)
ANCIENT = {
    'Russia_Samara_EBA_Yamnaya.AG': 'Yamnaya',
    'Russia_Kalmykia_EBA_Yamnaya.SG': 'Yamnaya',
    'Russia_Caucasus_EBA_Yamnaya.AG': 'Yamnaya',
    'Russia_Remontnoye_EBA_Yamnaya.SG': 'Yamnaya',
    'Russia_MLBA_Sintashta.AG': 'Sintashta',
    'Russia_MLBA_Sintashta.SG': 'Sintashta',
    'Iran_GanjDareh_N.AG': 'Iran_N',
    'Iran_HajjiFiruz_N.AG': 'Iran_N',
    'Iran_ShahrISokhta_BA2.AG': 'Indus_Periphery',
    'Iran_ShahrISokhta_BA2.SG': 'Indus_Periphery',
    'Iran_ShahrISokhta_BA3.AG': 'Indus_Periphery',
    'Iran_ShahrISokhta_BA1.AG': 'BMAC_related',
    'Turkmenistan_Gonur1_BA.AG': 'BMAC',
    'Turkmenistan_Gonur2_BA.AG': 'BMAC',
    'India_GreatAndaman_100BP.SG': 'Andamanese',
    'India_Harappan.AG': 'IVC_Rakhigarhi',
    'Pakistan_UpperIndus_IA.AG': 'Swat_IA',
    'Pakistan_LowerDir_IA.AG': 'Swat_IA',
    'Pakistan_Katelai_IA.AG': 'Swat_IA',
    'Pakistan_Aligrama_IA.AG': 'Swat_IA',
    'Pakistan_Loebanr_IA.AG': 'Swat_IA',
    'Pakistan_Udegram_IA.AG': 'Swat_IA',
    'Pakistan_Barikot_IA.AG': 'Swat_IA',
    'India_RoopkundA.AG': 'RoopkundA',
}

# Minimum SNPs for ancient samples (lenient)
MIN_SNPS_ANCIENT = 15000

# Bad suffixes to skip
BAD_SUFFIXES = ['_lc', '_contam', '_1d.rel', '_brother', '_mother', '_father',
                '_son', '_sister', '_daughter', '_dup', '_o1', '_o2', '_o3',
                '_oAfrica', '_oEastAsian', '_oLevant', '_oHighEEF', '_oLowEEF',
                '_oWestEurasian', '_oWestEurasia', '_oAegean', '_relative', '_rel']


def load_ind_file():
    """Load all individuals from AADR .ind file."""
    individuals = []
    with open(IND_FILE) as f:
        for i, line in enumerate(f):
            parts = line.split()
            if len(parts) >= 3:
                individuals.append({
                    'index': i,
                    'id': parts[0],
                    'sex': parts[1],
                    'group': parts[2],
                })
    return individuals


def select_samples(individuals):
    """Select target modern + ancient samples."""
    all_target_groups = {}
    all_target_groups.update(MODERN_SA)
    all_target_groups.update(MODERN_REF)
    all_target_groups.update(ANCIENT)

    selected = []
    pop_counts = {}

    for ind in individuals:
        group = ind['group']

        # Check if this group matches any target
        if group not in all_target_groups:
            # Check for partial match (e.g., Pakistan_Katelai_IA matches pattern)
            matched = False
            for pattern, label in ANCIENT.items():
                # For Pakistan_*_IA patterns, check if group starts with pattern prefix
                if group == pattern:
                    matched = True
                    break
            if not matched:
                continue

        # Check for bad suffixes in the sample ID or group
        has_bad = False
        for suffix in BAD_SUFFIXES:
            if suffix in group:
                has_bad = True
                break
        if has_bad:
            continue

        # Determine population label
        label = all_target_groups.get(group)
        if label is None:
            continue

        # Track count
        pop_counts[label] = pop_counts.get(label, 0) + 1

        selected.append({
            'index': ind['index'],
            'id': ind['id'],
            'sex': ind['sex'],
            'group': group,
            'label': label,
        })

    return selected, pop_counts


def extract_and_write(selected):
    """Extract genotypes for selected samples and write EIGENSTRAT files."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    n_samples = len(selected)
    sample_indices = [s['index'] for s in selected]

    # Load SNP file and filter to autosomes
    print("Loading SNP positions...")
    snps = []  # (line_index, chrom, rsid, cM, pos, ref, alt)
    with open(SNP_FILE) as f:
        for i, line in enumerate(f):
            parts = line.split()
            chrom = parts[1]
            if chrom in [str(c) for c in range(1, 23)]:
                snps.append((i, chrom, parts[0], parts[2], int(parts[3]), parts[4], parts[5]))
    print(f"  Autosomal SNPs: {len(snps):,}")

    # Open binary .geno
    print(f"Extracting genotypes for {n_samples} samples...")
    t0 = time.time()
    f = open(GENO_FILE, 'rb')
    mm = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)

    # Write .snp and .geno simultaneously
    out_geno = open(f"{OUTPUT_PREFIX}.geno", 'w')
    out_snp = open(f"{OUTPUT_PREFIX}.snp", 'w')

    n_written = 0
    n_all_missing = 0

    for si, (line_idx, chrom, rsid, cM, pos, ref, alt) in enumerate(snps):
        if si % 200000 == 0 and si > 0:
            elapsed = time.time() - t0
            rate = si / elapsed
            eta = (len(snps) - si) / rate
            print(f"  Progress: {si:,}/{len(snps):,} SNPs "
                  f"({elapsed:.0f}s elapsed, ~{eta:.0f}s remaining)")

        # Read this SNP's row from binary .geno
        offset = HEADER_BYTES + line_idx * BYTES_PER_ROW
        row_bytes = mm[offset:offset + BYTES_PER_ROW]

        # Extract genotypes for target samples
        genos = []
        n_missing = 0
        for ind_idx in sample_indices:
            byte_idx = ind_idx // 4
            # EIGENSOFT: big-endian bit packing
            bit_offset = 6 - (ind_idx % 4) * 2
            raw_val = (row_bytes[byte_idx] >> bit_offset) & 0x03
            geno_char = GENO_DECODE[raw_val]
            genos.append(geno_char)
            if geno_char == '9':
                n_missing += 1

        # Skip SNPs where ALL selected samples are missing
        if n_missing == n_samples:
            n_all_missing += 1
            continue

        # Write genotype line (no spaces, one char per sample)
        out_geno.write(''.join(genos) + '\n')
        # Write SNP line
        out_snp.write(f"{rsid:>20} {chrom:>3} {cM:>12} {pos:>12} {ref} {alt}\n")
        n_written += 1

    out_geno.close()
    out_snp.close()
    mm.close()
    f.close()

    elapsed = time.time() - t0
    print(f"  Extraction complete: {n_written:,} SNPs written, "
          f"{n_all_missing:,} all-missing skipped ({elapsed:.0f}s)")

    # Write .ind file
    out_ind = open(f"{OUTPUT_PREFIX}.ind", 'w')
    for s in selected:
        sex = s['sex']
        out_ind.write(f"{s['id']:>20} {sex} {s['label']}\n")
    out_ind.close()
    print(f"  Written {OUTPUT_PREFIX}.ind ({n_samples} samples)")

    return n_written


def main():
    print("=" * 70)
    print("AADR Subset Extraction for qpAdm (No Batch Effect)")
    print("=" * 70)

    individuals = load_ind_file()
    print(f"Total AADR individuals: {len(individuals):,}")

    selected, pop_counts = select_samples(individuals)
    print(f"\nSelected {len(selected)} samples:")
    for pop in sorted(pop_counts.keys()):
        print(f"  {pop}: {pop_counts[pop]}")

    n_snps = extract_and_write(selected)

    print(f"\n{'=' * 70}")
    print(f"Output: {OUTPUT_PREFIX}.geno/.snp/.ind")
    print(f"  Samples: {len(selected)}")
    print(f"  SNPs: {n_snps:,}")
    print(f"{'=' * 70}")


if __name__ == "__main__":
    main()
