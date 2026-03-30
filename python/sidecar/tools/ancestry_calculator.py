"""Maximum-likelihood ancestry estimation using pre-computed source frequencies.

Estimates IVC/Steppe/AASI proportions for a new sample by maximizing the
binomial log-likelihood of their genotypes given the source allele frequencies.
"""

import logging
import numpy as np
from scipy.optimize import minimize

logger = logging.getLogger(__name__)


def estimate_ancestry(dosages: list, matched_indices: list,
                      source_freqs: np.ndarray,
                      pop_freqs: dict = None,
                      qpadm_props: dict = None) -> dict:
    """Estimate ancestry proportions via maximum likelihood.

    Args:
        dosages: list of EIGENSTRAT dosage values (0, 1, 2) for the user
        matched_indices: list of SNP indices in the reference panel
        source_freqs: (n_total_snps, 3) array of IVC/Steppe/AASI source freqs
        pop_freqs: optional dict of pop -> freq array for finding closest pop
        qpadm_props: optional dict of pop -> (ivc, steppe, aasi)

    Returns: dict with ancestry proportions, std errors, closest population
    """
    user_dosage = np.array(dosages, dtype=np.float64)
    idx = np.array(matched_indices)
    sf = source_freqs[idx]  # (n_matched, 3)

    n_snps = len(dosages)
    logger.info(f"Estimating ancestry from {n_snps:,} SNPs")

    # Only filter SNPs where the mixed frequency would be degenerate
    # Keep SNPs where at least some differentiation exists
    snp_range = np.max(sf, axis=1) - np.min(sf, axis=1)
    valid = snp_range > 0.01  # keep SNPs with at least 1% diff between sources
    sf = sf[valid]
    user_dosage = user_dosage[valid]
    n_valid = len(user_dosage)
    logger.info(f"  {n_valid:,} informative SNPs (diff > 1%)")

    # Clip source freqs to avoid log(0)
    sf = np.clip(sf, 0.002, 0.998)

    def neg_log_likelihood(params):
        a_ivc, a_steppe = params
        a_aasi = 1.0 - a_ivc - a_steppe

        # Soft penalty for out-of-bounds
        penalty = 0.0
        if a_aasi < 0:
            penalty += 1e6 * a_aasi**2
        if a_ivc < 0:
            penalty += 1e6 * a_ivc**2
        if a_steppe < 0:
            penalty += 1e6 * a_steppe**2

        # Mixed allele frequency (ref allele freq)
        p = a_ivc * sf[:, 0] + a_steppe * sf[:, 1] + a_aasi * sf[:, 2]
        p = np.clip(p, 1e-6, 1 - 1e-6)

        # Binomial log-likelihood for diploid genotypes
        # dosage=2 (hom_ref): 2*log(p)
        # dosage=1 (het): log(2) + log(p) + log(1-p)
        # dosage=0 (hom_alt): 2*log(1-p)
        log_p = np.log(p)
        log_1mp = np.log(1 - p)

        ll = np.where(
            user_dosage == 2, 2 * log_p,
            np.where(
                user_dosage == 1, np.log(2) + log_p + log_1mp,
                2 * log_1mp
            )
        )

        # Normalize by number of SNPs to keep gradient scale manageable
        return -np.mean(ll) + penalty

    # Grid search for initial estimate (coarse)
    best_nll = np.inf
    best_x0 = (0.33, 0.33)
    for a_ivc in np.arange(0.1, 0.7, 0.1):
        for a_steppe in np.arange(0.05, 0.6, 0.1):
            a_aasi = 1.0 - a_ivc - a_steppe
            if a_aasi < -0.05 or a_aasi > 1.05:
                continue
            nll = neg_log_likelihood((a_ivc, a_steppe))
            if nll < best_nll:
                best_nll = nll
                best_x0 = (a_ivc, a_steppe)

    logger.info(f"  Grid search best: IVC={best_x0[0]:.2f}, Steppe={best_x0[1]:.2f}, "
                f"AASI={1-best_x0[0]-best_x0[1]:.2f} (NLL={best_nll:.4f})")

    # Fine optimization using Nelder-Mead (robust, doesn't need gradients)
    result = minimize(
        neg_log_likelihood, best_x0,
        method='Nelder-Mead',
        options={'xatol': 1e-5, 'fatol': 1e-8, 'maxiter': 5000},
    )

    a_ivc = float(result.x[0])
    a_steppe = float(result.x[1])
    a_aasi = float(1.0 - a_ivc - a_steppe)

    # Clamp and renormalize
    proportions = np.array([a_ivc, a_steppe, a_aasi])
    proportions = np.maximum(proportions, 0)
    proportions = proportions / proportions.sum()
    a_ivc, a_steppe, a_aasi = proportions

    # Compute standard errors via numerical Hessian
    se_ivc, se_steppe, se_aasi = _compute_standard_errors(
        neg_log_likelihood, result.x, n_valid
    )

    logger.info(f"  MLE: IVC={a_ivc:.4f}±{se_ivc:.4f}, "
                f"Steppe={a_steppe:.4f}±{se_steppe:.4f}, "
                f"AASI={a_aasi:.4f}±{se_aasi:.4f}")

    # Find closest reference population
    closest = _find_closest_population(a_ivc, a_steppe, a_aasi, qpadm_props)

    return {
        'ivc': round(a_ivc, 4),
        'steppe': round(a_steppe, 4),
        'aasi': round(a_aasi, 4),
        'std_errors': {
            'ivc': round(se_ivc, 4),
            'steppe': round(se_steppe, 4),
            'aasi': round(se_aasi, 4),
        },
        'n_snps_used': n_valid,
        'n_snps_matched': n_snps,
        'log_likelihood': round(float(-result.fun * n_valid), 2),
        'closest_population': closest,
    }


def _compute_standard_errors(neg_ll, x_opt, n_snps):
    """Compute standard errors via numerical Hessian."""
    h = 1e-4
    x = x_opt.copy()

    # Compute 2x2 Hessian
    f0 = neg_ll(x)
    H = np.zeros((2, 2))
    for i in range(2):
        for j in range(2):
            xpp = x.copy()
            xpm = x.copy()
            xmp = x.copy()
            xmm = x.copy()
            xpp[i] += h; xpp[j] += h
            xpm[i] += h; xpm[j] -= h
            xmp[i] -= h; xmp[j] += h
            xmm[i] -= h; xmm[j] -= h
            H[i, j] = (neg_ll(xpp) - neg_ll(xpm) - neg_ll(xmp) + neg_ll(xmm)) / (4 * h * h)

    # The Hessian is for the MEAN NLL, so multiply by n to get Fisher information
    H *= n_snps

    try:
        H_inv = np.linalg.inv(H)
        se_ivc = float(np.sqrt(max(H_inv[0, 0], 0)))
        se_steppe = float(np.sqrt(max(H_inv[1, 1], 0)))
        se_aasi = float(np.sqrt(max(H_inv[0, 0] + H_inv[1, 1] + 2*H_inv[0, 1], 0)))
    except np.linalg.LinAlgError:
        se_ivc = se_steppe = se_aasi = 0.0

    return se_ivc, se_steppe, se_aasi


def _find_closest_population(a_ivc, a_steppe, a_aasi, qpadm_props):
    """Find the reference population with the closest ancestry proportions."""
    if not qpadm_props:
        return None

    user = np.array([a_ivc, a_steppe, a_aasi])
    best_pop = None
    best_dist = np.inf

    for pop, (ivc, steppe, aasi) in qpadm_props.items():
        ref = np.array([ivc, steppe, aasi])
        dist = np.sqrt(np.sum((user - ref) ** 2))
        if dist < best_dist:
            best_dist = dist
            best_pop = pop

    return best_pop
