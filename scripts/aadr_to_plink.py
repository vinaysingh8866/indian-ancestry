#!/usr/bin/env python3
"""Convert AADR EIGENSTRAT binary .geno to PLINK BED format.

Performs hg19→GRCh38 liftover, finds overlapping SNPs with modern dataset,
extracts genotypes from binary packed format, writes PLINK BED/BIM/FAM.
"""

import math
import mmap
import os
import struct
import sys
import time
import numpy as np
from collections import defaultdict

# Paths
AADR_DIR = "data/aadr"
MODERN_DIR = "data/hgdp_1kg_joint"
GENO_FILE = f"{AADR_DIR}/v62.0_1240k_public.geno"
SNP_FILE = f"{AADR_DIR}/v62.0_1240k_public.snp"
IND_FILE = f"{AADR_DIR}/v62.0_1240k_public.ind"
SAMPLE_LIST = f"{AADR_DIR}/target_ancient_samples.txt"
MODERN_BIM = f"{MODERN_DIR}/target_qc.bim"
OUTPUT_PREFIX = f"{AADR_DIR}/ancient_extracted"

# EIGENSTRAT binary format
N_INDIVIDUALS = 17629
BYTES_PER_ROW = math.ceil(N_INDIVIDUALS / 4)  # 4408
HEADER_BYTES = BYTES_PER_ROW  # First row is header
# 2 bits per individual: 00=hom_ref(2), 01=het(1), 10=hom_alt(0), 11=missing(9)
GENO_MAP = {0: 2, 1: 1, 2: 0, 3: -1}  # -1 = missing


def load_target_samples():
    """Load target ancient sample indices from the sample list."""
    samples = []
    with open(SAMPLE_LIST) as f:
        next(f)  # skip header
        for line in f:
            parts = line.strip().split('\t')
            samples.append({
                'index': int(parts[0]),
                'id': parts[1],
                'sex': parts[2],
                'group': parts[3],
            })
    print(f"Target ancient samples: {len(samples)}")
    return samples


def load_aadr_snps():
    """Load AADR SNP positions (hg19)."""
    snps = []
    with open(SNP_FILE) as f:
        for line in f:
            parts = line.split()
            # rsID chr cM pos ref alt
            rsid = parts[0]
            chrom = parts[1]
            pos = int(parts[3])
            ref = parts[4]
            alt = parts[5]
            snps.append((rsid, chrom, pos, ref, alt))
    print(f"AADR SNPs loaded: {len(snps)}")
    return snps


def liftover_snps(aadr_snps):
    """Liftover AADR SNP positions from hg19 to GRCh38."""
    from pyliftover import LiftOver
    lo = LiftOver('hg19', 'hg38')

    lifted = []  # (aadr_index, chrom, grch38_pos, ref, alt)
    failed = 0
    t0 = time.time()

    for i, (rsid, chrom, pos, ref, alt) in enumerate(aadr_snps):
        if i % 200000 == 0 and i > 0:
            elapsed = time.time() - t0
            rate = i / elapsed
            eta = (len(aadr_snps) - i) / rate
            print(f"  Liftover: {i:,}/{len(aadr_snps):,} "
                  f"({failed:,} failed, {elapsed:.0f}s elapsed, ~{eta:.0f}s remaining)")

        # Skip non-autosomal
        if chrom not in [str(c) for c in range(1, 23)]:
            continue

        result = lo.convert_coordinate(f'chr{chrom}', pos - 1)  # 0-based for pyliftover
        if result and len(result) > 0:
            new_chrom = result[0][0].replace('chr', '')
            new_pos = result[0][1] + 1  # back to 1-based
            if new_chrom == chrom:  # same chromosome
                lifted.append((i, chrom, new_pos, ref, alt))
        else:
            failed += 1

    elapsed = time.time() - t0
    print(f"  Liftover complete: {len(lifted):,} succeeded, {failed:,} failed "
          f"({elapsed:.0f}s)")
    return lifted


def find_overlapping_snps(lifted_snps, modern_bim):
    """Find SNPs present in both AADR (lifted) and modern dataset."""
    # Load modern BIM into a lookup dict
    # Modern BIM format: chr  chr1:pos:ref:alt  0  pos  alt  ref
    modern_lookup = {}  # "chr:pos" -> (id, ref_allele, alt_allele)
    with open(modern_bim) as f:
        for line in f:
            parts = line.split()
            chrom = parts[0]
            snp_id = parts[1]
            pos = int(parts[3])
            alt = parts[4]  # A1 (usually alt)
            ref = parts[5]  # A2 (usually ref)
            key = f"{chrom}:{pos}"
            modern_lookup[key] = (snp_id, ref, alt)

    print(f"Modern SNPs loaded: {len(modern_lookup):,}")

    # Match
    overlapping = []  # (aadr_idx, modern_id, flip_needed)
    exact = 0
    flipped = 0
    complement = {'A': 'T', 'T': 'A', 'C': 'G', 'G': 'C'}

    for aadr_idx, chrom, pos, aadr_ref, aadr_alt in lifted_snps:
        key = f"{chrom}:{pos}"
        if key not in modern_lookup:
            continue

        mod_id, mod_ref, mod_alt = modern_lookup[key]

        # Check allele match (exact)
        if (aadr_ref == mod_ref and aadr_alt == mod_alt):
            overlapping.append((aadr_idx, mod_id, False))
            exact += 1
        elif (aadr_ref == mod_alt and aadr_alt == mod_ref):
            overlapping.append((aadr_idx, mod_id, True))  # need to flip
            flipped += 1
        # Check strand flip (complement)
        elif (complement.get(aadr_ref, '') == mod_ref and
              complement.get(aadr_alt, '') == mod_alt):
            overlapping.append((aadr_idx, mod_id, False))
            exact += 1
        elif (complement.get(aadr_ref, '') == mod_alt and
              complement.get(aadr_alt, '') == mod_ref):
            overlapping.append((aadr_idx, mod_id, True))
            flipped += 1

    print(f"Overlapping SNPs: {len(overlapping):,} "
          f"(exact: {exact:,}, flipped: {flipped:,})")
    return overlapping


def extract_genotypes(overlapping, target_samples):
    """Extract genotypes from binary .geno for target samples at overlapping SNPs."""
    n_snps = len(overlapping)
    n_samples = len(target_samples)
    sample_indices = [s['index'] for s in target_samples]

    print(f"Extracting {n_snps:,} SNPs x {n_samples} samples from binary .geno...")
    t0 = time.time()

    # Output: genotype matrix (SNPs x samples), PLINK BED coding
    # PLINK BED: 00=hom_A1(alt), 01=missing, 10=het, 11=hom_A2(ref)
    # We'll build the BED file directly

    # Open .geno with mmap
    geno_size = os.path.getsize(GENO_FILE)
    f = open(GENO_FILE, 'rb')
    mm = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)

    # PLINK BED: 3-byte magic header
    bed_data = bytearray([0x6C, 0x1B, 0x01])  # magic + SNP-major mode

    # Bytes per BED row = ceil(n_samples / 4)
    bed_bytes_per_row = math.ceil(n_samples / 4)

    for snp_i, (aadr_idx, mod_id, flip) in enumerate(overlapping):
        if snp_i % 50000 == 0 and snp_i > 0:
            elapsed = time.time() - t0
            rate = snp_i / elapsed
            eta = (n_snps - snp_i) / rate
            print(f"  Extracting: {snp_i:,}/{n_snps:,} "
                  f"({elapsed:.0f}s elapsed, ~{eta:.0f}s remaining)")

        # Read this SNP's row from .geno
        offset = HEADER_BYTES + aadr_idx * BYTES_PER_ROW
        row_bytes = mm[offset:offset + BYTES_PER_ROW]

        # Extract genotypes for target samples
        row_bed = bytearray(bed_bytes_per_row)
        for samp_i, ind_idx in enumerate(sample_indices):
            byte_idx = ind_idx // 4
            # EIGENSOFT uses big-endian bit packing: ind 0 = bits 6-7, ind 1 = bits 4-5, etc.
            bit_offset = 6 - (ind_idx % 4) * 2
            raw_val = (row_bytes[byte_idx] >> bit_offset) & 0x03

            # EIGENSTRAT: 00=2(hom_ref), 01=1(het), 10=0(hom_alt), 11=9(missing)
            geno = GENO_MAP[raw_val]

            if flip and geno >= 0:
                geno = 2 - geno  # flip ref/alt

            # Convert to PLINK BED encoding
            # PLINK: 00=hom_A1, 01=missing, 10=het, 11=hom_A2
            # A1=alt, A2=ref in our BIM
            # geno=0 -> hom_alt -> hom_A1 -> 00
            # geno=1 -> het -> 10
            # geno=2 -> hom_ref -> hom_A2 -> 11
            # geno=-1 -> missing -> 01
            if geno == 0:
                bed_val = 0b00  # hom A1
            elif geno == 1:
                bed_val = 0b10  # het
            elif geno == 2:
                bed_val = 0b11  # hom A2
            else:
                bed_val = 0b01  # missing

            bed_byte_idx = samp_i // 4
            bed_bit_offset = (samp_i % 4) * 2
            row_bed[bed_byte_idx] |= (bed_val << bed_bit_offset)

        bed_data.extend(row_bed)

    mm.close()
    f.close()

    elapsed = time.time() - t0
    print(f"  Extraction complete ({elapsed:.0f}s)")
    return bytes(bed_data)


def write_plink(bed_data, overlapping, target_samples, aadr_snps, lifted_map):
    """Write PLINK BED/BIM/FAM files."""
    prefix = OUTPUT_PREFIX

    # Write BED
    with open(f"{prefix}.bed", 'wb') as f:
        f.write(bed_data)
    print(f"Written {prefix}.bed ({len(bed_data):,} bytes)")

    # Build lifted position lookup: aadr_idx -> (chrom, grch38_pos)
    lifted_pos = {}
    for aadr_idx, chrom, pos, ref, alt in lifted_map:
        lifted_pos[aadr_idx] = (chrom, pos, ref, alt)

    # Write BIM
    with open(f"{prefix}.bim", 'w') as f:
        for aadr_idx, mod_id, flip in overlapping:
            chrom, pos, ref, alt = lifted_pos[aadr_idx]
            # Use modern variant ID for consistency
            # BIM: chr  id  cM  pos  A1(alt)  A2(ref)
            f.write(f"{chrom}\t{mod_id}\t0\t{pos}\t{alt}\t{ref}\n")
    print(f"Written {prefix}.bim ({len(overlapping):,} variants)")

    # Write FAM
    with open(f"{prefix}.fam", 'w') as f:
        for s in target_samples:
            # Simplify group for FID
            group = s['group'].split('.')[0] if '.' in s['group'] else s['group']
            sex_code = {'M': 1, 'F': 2}.get(s['sex'], 0)
            f.write(f"{group}\t{s['id']}\t0\t0\t{sex_code}\t-9\n")
    print(f"Written {prefix}.fam ({len(target_samples)} samples)")


def main():
    print("=" * 60)
    print("AADR EIGENSTRAT → PLINK Converter with hg19→GRCh38 Liftover")
    print("=" * 60)

    # Step 1: Load target samples
    target_samples = load_target_samples()

    # Step 2: Load AADR SNPs
    aadr_snps = load_aadr_snps()

    # Step 3: Liftover hg19 → GRCh38
    print("\nStep 1: Lifting over coordinates hg19 → GRCh38...")
    lifted = liftover_snps(aadr_snps)

    # Step 4: Find overlapping SNPs with modern dataset
    print("\nStep 2: Finding overlapping SNPs with modern dataset...")
    overlapping = find_overlapping_snps(lifted, MODERN_BIM)

    if len(overlapping) < 10000:
        print("ERROR: Too few overlapping SNPs! Check data and liftover.")
        sys.exit(1)

    # Step 5: Extract genotypes
    print("\nStep 3: Extracting genotypes from binary .geno...")
    bed_data = extract_genotypes(overlapping, target_samples)

    # Step 6: Write PLINK files
    print("\nStep 4: Writing PLINK files...")
    write_plink(bed_data, overlapping, target_samples, aadr_snps, lifted)

    print("\n" + "=" * 60)
    print(f"Done! Output: {OUTPUT_PREFIX}.bed/bim/fam")
    print(f"  SNPs: {len(overlapping):,}")
    print(f"  Samples: {len(target_samples)}")
    print("=" * 60)


if __name__ == "__main__":
    main()
