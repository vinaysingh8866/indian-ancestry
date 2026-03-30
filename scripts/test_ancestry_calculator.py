#!/usr/bin/env python3
"""Test the ancestry calculator by extracting a known PJL sample from reference."""

import os
import sys
import time
import pickle
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from python.sidecar.tools.ancestry_calculator import estimate_ancestry

QPADM_PROPORTIONS = {
    'PJL':     (0.387, 0.310, 0.303),
    'GIH':     (0.397, 0.274, 0.329),
    'STU':     (0.400, 0.166, 0.434),
    'ITU':     (0.420, 0.176, 0.404),
    'BEB':     (0.215, 0.206, 0.579),
    'Balochi': (0.609, 0.379, 0.012),
    'Kalash':  (0.438, 0.459, 0.103),
    'Pathan':  (0.424, 0.448, 0.128),
    'Brahui':  (0.640, 0.367, 0.000),
    'Sindhi':  (0.472, 0.364, 0.163),
}


def main():
    print("Loading reference cache...")
    data = np.load("python/sidecar/data/reference_cache.npz", allow_pickle=True)
    with open("python/sidecar/data/reference_cache_rsid_idx.pkl", 'rb') as f:
        rsid_to_idx = pickle.load(f)

    source_freqs = data['source_freqs']
    rsids = data['rsids'].tolist()

    # Load .ind to find a PJL sample
    print("Finding test samples...")
    ind_file = "results/qpadm_aadr/subset.ind"
    individuals = []
    with open(ind_file) as f:
        for line in f:
            parts = line.split()
            individuals.append({'id': parts[0], 'pop': parts[2]})

    # Test with first PJL, STU, Kalash, and Balochi sample
    test_pops = ['PJL', 'STU', 'Kalash', 'Balochi']
    geno_file = "results/qpadm_aadr/subset.geno"

    for test_pop in test_pops:
        # Find first sample of this population
        sample_idx = None
        for i, ind in enumerate(individuals):
            if ind['pop'] == test_pop:
                sample_idx = i
                break

        if sample_idx is None:
            print(f"  No {test_pop} sample found")
            continue

        print(f"\n{'='*60}")
        print(f"Testing: {individuals[sample_idx]['id']} ({test_pop})")
        print(f"Expected: IVC={QPADM_PROPORTIONS[test_pop][0]:.3f}, "
              f"Steppe={QPADM_PROPORTIONS[test_pop][1]:.3f}, "
              f"AASI={QPADM_PROPORTIONS[test_pop][2]:.3f}")

        # Extract this sample's genotypes from .geno
        print("  Extracting genotypes...")
        matched_indices = []
        dosages = []
        n_snps = len(rsids)

        # Read genotype for this sample from each line
        # Sample every 10th SNP for speed (still gives ~115K SNPs)
        with open(geno_file) as f:
            for snp_idx, line in enumerate(f):
                if snp_idx % 10 != 0:  # subsample for speed
                    continue
                line = line.rstrip('\n')
                if sample_idx < len(line):
                    g = line[sample_idx]
                    if g != '9':
                        matched_indices.append(snp_idx)
                        dosages.append(int(g))

        print(f"  Extracted {len(matched_indices):,} genotypes")

        t0 = time.time()
        result = estimate_ancestry(
            dosages, matched_indices,
            source_freqs,
            qpadm_props=QPADM_PROPORTIONS,
        )
        elapsed = time.time() - t0

        print(f"  Result: IVC={result['ivc']:.3f}±{result['std_errors']['ivc']:.4f}, "
              f"Steppe={result['steppe']:.3f}±{result['std_errors']['steppe']:.4f}, "
              f"AASI={result['aasi']:.3f}±{result['std_errors']['aasi']:.4f}")
        print(f"  Closest population: {result['closest_population']}")
        print(f"  SNPs used: {result['n_snps_used']:,}")
        print(f"  Time: {elapsed:.1f}s")


if __name__ == "__main__":
    main()
