#!/usr/bin/env python3
"""Extract target ancient samples from AADR v62.0 for ancestry analysis."""

import re
import sys

AADR_DIR = "data/aadr"
IND_FILE = f"{AADR_DIR}/v62.0_1240k_public.ind"
ANNO_FILE = f"{AADR_DIR}/v62.0_1240k_public.anno"
OUTPUT = f"{AADR_DIR}/target_ancient_samples.txt"

# Group patterns to extract
TARGET_PATTERNS = [
    r"Russia_Samara_EBA_Yamnaya",
    r"Russia_Kalmykia_EBA_Yamnaya",
    r"Russia_.*_EBA_Yamnaya",
    r"Russia_MLBA_Sintashta",
    r"Iran_GanjDareh_N",
    r"Iran_HajjiFiruz_N",
    r"Iran_HajjiFiruz_ChL",
    r"India_Harappan",
    r"India_GreatAndaman",
    r"Iran_ShahrISokhta_BA2",
    r"Iran_ShahrISokhta_BA3",
    r"Turkmenistan_Gonur.*_BA",
    r"Pakistan_.*_IA",
    r"India_RoopkundA",
]

# Suffixes indicating low quality or relatives
BAD_SUFFIXES = ["_lc", "_contam", "_1d.rel", "_brother", "_mother", "_father", "_son"]
MIN_SNPS = 30000  # minimum SNPs hit
FORCE_INCLUDE = {"I6113_d.AG"}  # Rakhigarhi — low coverage but critical


def main():
    # Read .ind file to get sample index, ID, sex, group
    ind_samples = []
    with open(IND_FILE) as f:
        for i, line in enumerate(f):
            parts = line.split()
            if len(parts) >= 3:
                ind_samples.append((i, parts[0], parts[1], parts[2]))

    print(f"Total individuals in .ind: {len(ind_samples)}")

    # Read .anno for SNP counts and assessment
    anno_data = {}  # genetic_id -> (snp_count, assessment, group_id)
    with open(ANNO_FILE) as f:
        header = next(f)
        for line in f:
            cols = line.strip().split('\t')
            if len(cols) >= 41:
                gid = cols[0]
                group = cols[13] if len(cols) > 13 else ""
                try:
                    snp_count = int(cols[22]) if cols[22].strip() else 0
                except (ValueError, IndexError):
                    snp_count = 0
                assessment = cols[40] if len(cols) > 40 else ""
                anno_data[gid] = (snp_count, assessment, group)

    # Match samples to target patterns
    selected = []
    pattern_re = re.compile("|".join(f"({p})" for p in TARGET_PATTERNS))

    for idx, sid, sex, group in ind_samples:
        # Strip trailing .AG, .SG, .DG, .HO for matching
        group_base = re.sub(r"\.(AG|SG|DG|HO)$", "", group)

        if not pattern_re.search(group_base):
            continue

        # Check quality suffixes
        has_bad_suffix = any(s in group_base for s in BAD_SUFFIXES)
        # Also skip _o variants (outliers) except main groups
        if re.search(r"_o\d*$", group_base) or re.search(r"_o[A-Z]", group_base):
            has_bad_suffix = True

        # Get anno data
        snp_count, assessment, _ = anno_data.get(sid, (0, "", ""))

        # Apply filters
        force = sid in FORCE_INCLUDE
        if not force:
            if has_bad_suffix:
                continue
            if snp_count < MIN_SNPS:
                continue
            if "FAIL" in assessment.upper():
                continue

        selected.append({
            "index": idx,
            "id": sid,
            "sex": sex,
            "group": group,
            "snps": snp_count,
            "assessment": assessment,
            "forced": force and (snp_count < MIN_SNPS or has_bad_suffix),
        })

    # Print summary by group
    from collections import Counter
    group_counts = Counter()
    for s in selected:
        # Simplify group name for display
        g = re.sub(r"\.(AG|SG|DG|HO)$", "", s["group"])
        group_counts[g] += 1

    print(f"\nSelected {len(selected)} ancient samples:")
    for g, c in sorted(group_counts.items()):
        print(f"  {g}: {c}")

    # Write output
    with open(OUTPUT, 'w') as f:
        f.write("index\tsample_id\tsex\tgroup\tsnps\tassessment\tforced\n")
        for s in selected:
            f.write(f"{s['index']}\t{s['id']}\t{s['sex']}\t{s['group']}\t"
                    f"{s['snps']}\t{s['assessment']}\t{s['forced']}\n")

    print(f"\nWritten to {OUTPUT}")


if __name__ == "__main__":
    main()
