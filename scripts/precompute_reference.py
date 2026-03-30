#!/usr/bin/env python3
"""Pre-compute reference data for the ancestry health calculator.

Reads the AADR subset (subset.geno/.snp/.ind) and produces a cached numpy file
containing:
  - rsid-to-index mapping
  - ref/alt alleles per SNP
  - Inferred source allele frequencies (IVC, Steppe, AASI) via regression
  - PCA loadings for projecting new samples
  - Per-population allele frequencies (for health variant context)

Output: python/sidecar/data/reference_cache.npz (~50-100MB)
"""

import os
import sys
import time
import numpy as np

SUBSET_DIR = "results/qpadm_aadr"
OUTPUT_DIR = "python/sidecar/data"
OUTPUT_FILE = f"{OUTPUT_DIR}/reference_cache.npz"

# qpAdm Model C results: population -> (IVC, Steppe, AASI)
QPADM_PROPORTIONS = {
    'PJL':     (0.387, 0.310, 0.303),
    'GIH':     (0.397, 0.274, 0.329),
    'STU':     (0.400, 0.166, 0.434),
    'ITU':     (0.420, 0.176, 0.404),
    'BEB':     (0.215, 0.206, 0.579),
    'Balochi': (0.609, 0.379, 0.012),
    'Kalash':  (0.438, 0.459, 0.103),
    'Pathan':  (0.424, 0.448, 0.128),
    'Brahui':  (0.640, 0.367, 0.000),  # clamped from -0.007
    'Sindhi':  (0.472, 0.364, 0.163),
}

# Additional populations to compute allele frequencies for (health context)
ALL_POPS = list(QPADM_PROPORTIONS.keys()) + [
    'French', 'Yoruba', 'Han', 'Mbuti', 'Papuan',
    'Sintashta', 'Iran_N', 'Indus_Periphery', 'Yamnaya',
    'Swat_IA', 'RoopkundA', 'Hazara', 'Makrani', 'Burusho',
    'Bengali', 'Punjabi', 'Mala', 'Irula', 'Kapu', 'Andamanese',
]


def load_snp_file(snp_file):
    """Load SNP details: rsid, chrom, pos, ref, alt."""
    rsids = []
    chroms = []
    positions = []
    refs = []
    alts = []
    with open(snp_file) as f:
        for line in f:
            parts = line.split()
            rsids.append(parts[0])
            chroms.append(parts[1])
            positions.append(int(parts[3]))
            refs.append(parts[4])
            alts.append(parts[5])
    return rsids, chroms, positions, refs, alts


def load_ind_file(ind_file):
    """Load individuals: id, sex, population."""
    ids = []
    pops = []
    with open(ind_file) as f:
        for line in f:
            parts = line.split()
            ids.append(parts[0])
            pops.append(parts[2])
    return ids, pops


def compute_allele_frequencies(geno_file, n_snps, ind_pops, target_pops):
    """Compute per-population allele frequencies from text .geno file.

    Returns: dict of pop -> np.array(n_snps) of ref allele frequencies
    """
    # Build population -> sample indices mapping
    pop_indices = {}
    for i, pop in enumerate(ind_pops):
        if pop in target_pops:
            if pop not in pop_indices:
                pop_indices[pop] = []
            pop_indices[pop].append(i)

    # Initialize accumulators
    pop_ref_sum = {pop: np.zeros(n_snps, dtype=np.float64) for pop in pop_indices}
    pop_total = {pop: np.zeros(n_snps, dtype=np.float64) for pop in pop_indices}

    print(f"  Reading {n_snps:,} SNPs from .geno file...")
    t0 = time.time()

    with open(geno_file) as f:
        for snp_idx, line in enumerate(f):
            if snp_idx % 200000 == 0 and snp_idx > 0:
                elapsed = time.time() - t0
                rate = snp_idx / elapsed
                eta = (n_snps - snp_idx) / rate
                print(f"    {snp_idx:,}/{n_snps:,} ({elapsed:.0f}s, ~{eta:.0f}s remaining)")

            line = line.rstrip('\n')
            for pop, indices in pop_indices.items():
                for idx in indices:
                    if idx < len(line):
                        g = line[idx]
                        if g != '9':
                            dosage = int(g)  # 2=hom_ref, 1=het, 0=hom_alt
                            pop_ref_sum[pop][snp_idx] += dosage
                            pop_total[pop][snp_idx] += 2  # diploid

    # Convert to frequencies
    pop_freqs = {}
    for pop in pop_indices:
        with np.errstate(divide='ignore', invalid='ignore'):
            freqs = np.where(pop_total[pop] > 0,
                             pop_ref_sum[pop] / pop_total[pop],
                             np.nan)
        pop_freqs[pop] = freqs

    elapsed = time.time() - t0
    print(f"  Allele frequencies computed in {elapsed:.0f}s")

    return pop_freqs, pop_indices


def regress_source_frequencies(pop_freqs, qpadm_props):
    """Regress source allele frequencies (IVC, Steppe, AASI) from observed
    population frequencies and known qpAdm proportions.

    For each SNP j:
      f_pop(j) = c_IVC * f_IVC(j) + c_Steppe * f_Steppe(j) + c_AASI * f_AASI(j)

    Solve via least-squares across populations.
    """
    pops = list(qpadm_props.keys())
    n_pops = len(pops)

    # Coefficient matrix: (n_pops, 3)
    C = np.array([qpadm_props[p] for p in pops])

    # Get number of SNPs from first population
    n_snps = len(pop_freqs[pops[0]])

    # Build observed frequency matrix: (n_snps, n_pops)
    F_obs = np.column_stack([pop_freqs[p] for p in pops])

    # Handle NaN: replace with mean across populations for that SNP
    for j in range(n_snps):
        row = F_obs[j]
        nan_mask = np.isnan(row)
        if nan_mask.any():
            if nan_mask.all():
                F_obs[j] = 0.5  # complete missing → uninformative
            else:
                F_obs[j, nan_mask] = np.nanmean(row)

    # Solve: F_obs = source_freqs @ C.T
    # => source_freqs = F_obs @ pinv(C.T) = F_obs @ pinv(C).T
    # Using lstsq for each SNP: C @ x = f_obs[j]
    # Batch: X = (C^T C)^-1 C^T F_obs^T
    print("  Regressing source frequencies...")
    t0 = time.time()

    # Least-squares solution: source_freqs = F_obs @ C @ inv(C.T @ C)
    # Or equivalently: for each SNP, solve C @ x = f_obs
    CTC_inv = np.linalg.inv(C.T @ C)
    source_freqs = F_obs @ C @ CTC_inv  # (n_snps, 3): IVC, Steppe, AASI

    # Clip to valid range
    source_freqs = np.clip(source_freqs, 0.001, 0.999)

    elapsed = time.time() - t0
    print(f"  Source frequencies computed in {elapsed:.1f}s")
    print(f"  Mean source freqs - IVC: {np.mean(source_freqs[:, 0]):.3f}, "
          f"Steppe: {np.mean(source_freqs[:, 1]):.3f}, "
          f"AASI: {np.mean(source_freqs[:, 2]):.3f}")

    return source_freqs


def compute_pca_loadings(pop_freqs, qpadm_pops, geno_file, ind_pops, n_snps, n_components=10):
    """Compute PCA loadings from reference modern populations.

    Uses the qpAdm populations as the reference for PCA.
    Returns: means, stds, loadings (eigenvectors), eigenvalues, reference_coords
    """
    print("  Computing PCA loadings...")
    t0 = time.time()

    pops = list(qpadm_pops.keys())

    # Build sample indices for qpAdm populations
    sample_indices = []
    sample_pops = []
    for i, pop in enumerate(ind_pops):
        if pop in pops:
            sample_indices.append(i)
            sample_pops.append(pop)

    n_samples = len(sample_indices)
    print(f"    Using {n_samples} samples from {len(pops)} populations")

    # Read genotypes for these samples
    genotype_matrix = np.full((n_samples, n_snps), np.nan, dtype=np.float32)

    with open(geno_file) as f:
        for snp_idx, line in enumerate(f):
            line = line.rstrip('\n')
            for si, idx in enumerate(sample_indices):
                if idx < len(line):
                    g = line[idx]
                    if g != '9':
                        genotype_matrix[si, snp_idx] = int(g)

    # Mean-impute missing values per SNP
    snp_means = np.nanmean(genotype_matrix, axis=0)
    snp_means = np.where(np.isnan(snp_means), 1.0, snp_means)  # default to 1 if all missing

    for j in range(n_snps):
        nan_mask = np.isnan(genotype_matrix[:, j])
        if nan_mask.any():
            genotype_matrix[nan_mask, j] = snp_means[j]

    # Filter to SNPs with variance > 0
    snp_stds = np.std(genotype_matrix, axis=0)
    valid_snps = snp_stds > 0.01
    n_valid = np.sum(valid_snps)
    print(f"    {n_valid:,} SNPs with sufficient variance")

    # Center and scale
    G = genotype_matrix[:, valid_snps]
    means = snp_means[valid_snps]
    stds = snp_stds[valid_snps]
    G_centered = (G - means) / stds

    # SVD for PCA
    # G_centered = U @ S @ Vt
    # PC coords = G_centered @ V = U @ S
    # Loadings = V (for projecting new samples)
    n_components = min(n_components, n_samples - 1, n_valid)
    U, S, Vt = np.linalg.svd(G_centered, full_matrices=False)
    eigenvalues = (S[:n_components] ** 2) / (n_samples - 1)
    loadings = Vt[:n_components].T  # (n_valid_snps, n_components)
    coords = U[:, :n_components] * S[:n_components]  # (n_samples, n_components)

    # Map valid_snps back to full index
    valid_indices = np.where(valid_snps)[0]

    elapsed = time.time() - t0
    print(f"    PCA computed in {elapsed:.0f}s ({n_components} components)")
    total_var = np.sum(S**2) / (n_samples - 1)
    for i in range(min(5, n_components)):
        pct = eigenvalues[i] / total_var * 100
        print(f"      PC{i+1}: {pct:.1f}% variance")

    return {
        'means': means.astype(np.float32),
        'stds': stds.astype(np.float32),
        'loadings': loadings.astype(np.float32),
        'eigenvalues': eigenvalues.astype(np.float32),
        'valid_snp_indices': valid_indices.astype(np.int32),
        'coords': coords.astype(np.float32),
        'sample_pops': np.array(sample_pops),
    }


def main():
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    print("=" * 70)
    print("PRE-COMPUTING REFERENCE DATA FOR ANCESTRY HEALTH CALCULATOR")
    print("=" * 70)

    # Load SNP metadata
    print("\n[1/5] Loading SNP metadata...")
    rsids, chroms, positions, refs, alts = load_snp_file(f"{SUBSET_DIR}/subset.snp")
    n_snps = len(rsids)
    print(f"  {n_snps:,} SNPs loaded")

    # Build rsid -> index
    rsid_to_idx = {rsid: i for i, rsid in enumerate(rsids)}

    # Load individual metadata
    print("\n[2/5] Loading individual metadata...")
    ind_ids, ind_pops = load_ind_file(f"{SUBSET_DIR}/subset.ind")
    n_ind = len(ind_ids)
    print(f"  {n_ind} individuals loaded")

    # Compute allele frequencies
    print("\n[3/5] Computing per-population allele frequencies...")
    target_pops = set(ALL_POPS)
    pop_freqs, pop_indices = compute_allele_frequencies(
        f"{SUBSET_DIR}/subset.geno", n_snps, ind_pops, target_pops
    )
    print(f"  Frequencies computed for {len(pop_freqs)} populations")
    for pop in sorted(pop_indices.keys()):
        n = len(pop_indices[pop])
        valid = np.sum(~np.isnan(pop_freqs[pop]))
        print(f"    {pop}: {n} samples, {valid:,} non-missing SNPs")

    # Regress source frequencies
    print("\n[4/5] Regressing source allele frequencies (IVC/Steppe/AASI)...")
    source_freqs = regress_source_frequencies(pop_freqs, QPADM_PROPORTIONS)

    # Compute PCA loadings
    print("\n[5/5] Computing PCA loadings...")
    pca_data = compute_pca_loadings(
        pop_freqs, QPADM_PROPORTIONS,
        f"{SUBSET_DIR}/subset.geno", ind_pops, n_snps
    )

    # Save everything
    print(f"\nSaving to {OUTPUT_FILE}...")

    # Convert pop_freqs to a structured format
    pop_freq_arrays = {}
    for pop, freqs in pop_freqs.items():
        pop_freq_arrays[f"pop_freq_{pop}"] = freqs.astype(np.float32)

    np.savez_compressed(
        OUTPUT_FILE,
        # SNP metadata
        rsids=np.array(rsids),
        chroms=np.array(chroms),
        positions=np.array(positions, dtype=np.int32),
        refs=np.array(refs),
        alts=np.array(alts),
        # Source frequencies (n_snps, 3): IVC, Steppe, AASI
        source_freqs=source_freqs.astype(np.float32),
        # PCA
        pca_means=pca_data['means'],
        pca_stds=pca_data['stds'],
        pca_loadings=pca_data['loadings'],
        pca_eigenvalues=pca_data['eigenvalues'],
        pca_valid_snp_indices=pca_data['valid_snp_indices'],
        pca_ref_coords=pca_data['coords'],
        pca_ref_pops=pca_data['sample_pops'],
        # Population frequencies
        **pop_freq_arrays,
    )

    file_size = os.path.getsize(OUTPUT_FILE) / (1024 * 1024)
    print(f"  Saved: {file_size:.1f} MB")

    # Also save rsid_to_idx as a separate pickle (numpy doesn't handle dicts well)
    import pickle
    idx_file = OUTPUT_FILE.replace('.npz', '_rsid_idx.pkl')
    with open(idx_file, 'wb') as f:
        pickle.dump(rsid_to_idx, f)
    idx_size = os.path.getsize(idx_file) / (1024 * 1024)
    print(f"  rsid index: {idx_size:.1f} MB")

    print(f"\n{'=' * 70}")
    print("REFERENCE DATA PRE-COMPUTATION COMPLETE")
    print(f"  SNPs: {n_snps:,}")
    print(f"  Source freq shape: {source_freqs.shape}")
    print(f"  PCA components: {pca_data['loadings'].shape[1]}")
    print(f"  PCA valid SNPs: {len(pca_data['valid_snp_indices']):,}")
    print(f"  Population freqs: {len(pop_freqs)} populations")
    print(f"{'=' * 70}")


if __name__ == "__main__":
    main()
