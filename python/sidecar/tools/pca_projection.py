"""Project user genotypes onto the reference PCA space."""

import logging
import numpy as np

logger = logging.getLogger(__name__)


def project_onto_pca(dosages: list, matched_indices: list,
                     pca_means: np.ndarray, pca_stds: np.ndarray,
                     pca_loadings: np.ndarray,
                     pca_valid_snp_indices: np.ndarray,
                     pca_ref_coords: np.ndarray,
                     pca_ref_pops: np.ndarray) -> dict:
    """Project a user's genotypes onto the reference PCA space.

    Args:
        dosages: user's EIGENSTRAT dosage at matched SNPs
        matched_indices: reference panel SNP indices for matched SNPs
        pca_means: per-SNP mean from reference PCA (only valid SNPs)
        pca_stds: per-SNP std from reference PCA
        pca_loadings: (n_valid_snps, n_components) PCA loading matrix
        pca_valid_snp_indices: which SNPs from the full panel were used in PCA
        pca_ref_coords: (n_ref_samples, n_components) reference coordinates
        pca_ref_pops: population labels for reference samples

    Returns: dict with projected coordinates and reference context
    """
    n_components = pca_loadings.shape[1]
    n_pca_snps = len(pca_valid_snp_indices)

    # Build a mapping: pca_valid_snp_index -> position in PCA arrays
    pca_snp_set = set(pca_valid_snp_indices.tolist())
    pca_idx_map = {int(v): i for i, v in enumerate(pca_valid_snp_indices)}

    # Find overlap between user's matched SNPs and PCA SNPs
    user_matched_set = set(int(i) for i in matched_indices)
    overlap_snps = user_matched_set & pca_snp_set

    if len(overlap_snps) < 1000:
        logger.warning(f"Too few PCA-overlapping SNPs: {len(overlap_snps)}")
        return {'coordinates': [0.0] * n_components, 'n_snps_used': len(overlap_snps)}

    logger.info(f"PCA projection: {len(overlap_snps):,} overlapping SNPs")

    # Build user genotype vector aligned to PCA SNPs
    # Create a lookup: matched_index -> dosage
    idx_to_dosage = dict(zip(matched_indices, dosages))

    user_vec = np.full(n_pca_snps, np.nan, dtype=np.float64)
    for snp_idx in overlap_snps:
        pca_pos = pca_idx_map[snp_idx]
        user_vec[pca_pos] = idx_to_dosage[snp_idx]

    # Mean-impute missing PCA SNPs
    missing_mask = np.isnan(user_vec)
    user_vec[missing_mask] = pca_means[missing_mask]

    # Center and scale using reference parameters (guard against zero variance)
    safe_stds = np.where(pca_stds > 0, pca_stds, 1.0)
    user_centered = (user_vec - pca_means) / safe_stds

    # Project: coords = user_centered @ loadings
    coords = user_centered @ pca_loadings  # (n_components,)

    # Compute mean coordinates per reference population for context
    pop_mean_coords = {}
    unique_pops = np.unique(pca_ref_pops)
    for pop in unique_pops:
        mask = pca_ref_pops == pop
        pop_mean_coords[pop] = pca_ref_coords[mask].mean(axis=0).tolist()

    return {
        'coordinates': coords.tolist(),
        'n_snps_used': len(overlap_snps),
        'n_snps_imputed': int(missing_mask.sum()),
        'reference_centroids': pop_mean_coords,
    }
