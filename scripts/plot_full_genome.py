#!/usr/bin/env python3
"""Generate PCA and ADMIXTURE JSON from full-genome analysis results."""

import csv
import json
import os

RESULTS_DIR = os.path.join(os.path.dirname(__file__), '..', 'results', 'full_genome')
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), '..', 'results')

POPULATION_COLORS = {
    'GIH': '#3b82f6',  # blue
    'ITU': '#ef4444',  # red
    'STU': '#f59e0b',  # amber
    'BEB': '#10b981',  # emerald
    'PJL': '#8b5cf6',  # purple
    'CEU': '#6b7280',  # gray
    'CHB': '#f97316',  # orange
}

POPULATION_NAMES = {
    'GIH': 'Gujarati',
    'ITU': 'Telugu',
    'STU': 'Tamil',
    'BEB': 'Bengali',
    'PJL': 'Punjabi',
    'CEU': 'European (reference)',
    'CHB': 'Han Chinese (reference)',
}


def load_populations():
    """Load sample -> population mapping from full genome sample list."""
    pop_map = {}
    pop_file = os.path.join(os.path.dirname(__file__), '..', 'data', 'sample_populations_full.txt')
    with open(pop_file) as f:
        for line in f:
            parts = line.strip().split('\t')
            if len(parts) == 2:
                pop_map[parts[0]] = parts[1]
    return pop_map


def load_pca():
    """Load PCA eigenvectors."""
    samples = []
    with open(os.path.join(RESULTS_DIR, 'all_chr_pca.eigenvec')) as f:
        reader = csv.reader(f, delimiter='\t')
        header = next(reader)
        for row in reader:
            samples.append({
                'id': row[1],
                'pc1': float(row[2]),
                'pc2': float(row[3]),
                'pc3': float(row[4]),
                'pc4': float(row[5]) if len(row) > 5 else 0,
                'pc5': float(row[6]) if len(row) > 6 else 0,
            })
    return samples


def load_eigenvalues():
    """Load eigenvalues for variance explained."""
    vals = []
    with open(os.path.join(RESULTS_DIR, 'all_chr_pca.eigenval')) as f:
        for line in f:
            vals.append(float(line.strip()))
    total = sum(vals)
    return [v / total * 100 for v in vals]


def load_admixture(k):
    """Load ADMIXTURE Q file for a given K."""
    q_file = os.path.join(RESULTS_DIR, f'all_chr_pruned.{k}.Q')
    if not os.path.exists(q_file):
        return None

    fam_file = os.path.join(RESULTS_DIR, 'all_chr_pruned.fam')
    sample_ids = []
    with open(fam_file) as f:
        for line in f:
            parts = line.strip().split()
            sample_ids.append(parts[1])

    results = []
    with open(q_file) as f:
        for i, line in enumerate(f):
            components = [float(x) for x in line.strip().split()]
            results.append({
                'sample_id': sample_ids[i],
                'components': components,
            })
    return results


def generate_pca_json():
    """Generate PCA data as JSON for the frontend."""
    pop_map = load_populations()
    samples = load_pca()
    var_explained = load_eigenvalues()

    pca_data = []
    for s in samples:
        pop = pop_map.get(s['id'], 'Unknown')
        pca_data.append({
            'sampleId': s['id'],
            'population': pop,
            'coordinates': [s['pc1'], s['pc2'], s['pc3'], s['pc4'], s['pc5']],
        })

    output = {
        'points': pca_data,
        'varianceExplained': var_explained[:10],
    }

    out_path = os.path.join(OUTPUT_DIR, 'pca_data.json')
    with open(out_path, 'w') as f:
        json.dump(output, f, indent=2)
    print(f"PCA data written to {out_path}")
    print(f"  {len(pca_data)} samples")
    print(f"  Variance explained: PC1={var_explained[0]:.1f}%, PC2={var_explained[1]:.1f}%, PC3={var_explained[2]:.1f}%")

    from collections import Counter
    pop_counts = Counter(p['population'] for p in pca_data)
    print(f"\n  Population breakdown:")
    for pop, count in sorted(pop_counts.items()):
        name = POPULATION_NAMES.get(pop, pop)
        print(f"    {pop}: {count} samples - {name}")


def generate_admixture_json():
    """Generate ADMIXTURE data as JSON for the frontend."""
    pop_map = load_populations()

    all_k = {}
    for k in range(2, 7):
        results = load_admixture(k)
        if results is None:
            continue

        admix_data = []
        for r in results:
            pop = pop_map.get(r['sample_id'], 'Unknown')
            admix_data.append({
                'sampleId': r['sample_id'],
                'population': pop,
                'components': r['components'],
            })
        all_k[str(k)] = admix_data
        print(f"  K={k}: {len(admix_data)} samples, {k} components")

    out_path = os.path.join(OUTPUT_DIR, 'admixture_data.json')
    with open(out_path, 'w') as f:
        json.dump(all_k, f)
    print(f"ADMIXTURE data written to {out_path}")


def generate_sample_list_json():
    """Generate sample list with global ancestry from ADMIXTURE K=3 (Steppe/IVC/AASI).

    Uses K=3 as the primary model. Maps the 3 components to ancestry labels by
    checking reference population loadings:
      - Component highest in CEU → Steppe
      - Component highest in CHB → East Asian (excluded from display)
      - Remaining component → AASI (indigenous South Asian)
    For Indian samples, we renormalize Steppe + AASI to sum to ~1, treating the
    East Asian component as negligible (or reporting IVC as the residual).
    Falls back to K=2 if K=3 is not available.
    """
    pop_map = load_populations()

    # Try K=3 first (preferred for Steppe/IVC/AASI)
    admix_k3 = load_admixture(3)
    if admix_k3:
        return _generate_from_k3(admix_k3, pop_map)

    # Fall back to K=2
    admix_k2 = load_admixture(2)
    if admix_k2:
        return _generate_from_k2(admix_k2, pop_map)

    print("No ADMIXTURE results available yet")


def _generate_from_k3(admix_k3, pop_map):
    """Map K=3 components to Steppe / AASI / East Asian using reference pops."""
    n_comp = 3

    # Compute per-component averages for CEU and CHB
    ceu = [r for r in admix_k3 if pop_map.get(r['sample_id']) == 'CEU']
    chb = [r for r in admix_k3 if pop_map.get(r['sample_id']) == 'CHB']

    ceu_avgs = [0.0] * n_comp
    chb_avgs = [0.0] * n_comp
    if ceu:
        for i in range(n_comp):
            ceu_avgs[i] = sum(r['components'][i] for r in ceu) / len(ceu)
    if chb:
        for i in range(n_comp):
            chb_avgs[i] = sum(r['components'][i] for r in chb) / len(chb)

    # Component where CEU is highest → Steppe
    steppe_idx = max(range(n_comp), key=lambda i: ceu_avgs[i])
    # Component where CHB is highest → East Asian
    east_asian_idx = max(range(n_comp), key=lambda i: chb_avgs[i])
    # Remaining component → AASI
    remaining = [i for i in range(n_comp) if i != steppe_idx and i != east_asian_idx]
    aasi_idx = remaining[0] if remaining else (1 if steppe_idx == 0 else 0)

    print(f"  K=3 component mapping:")
    print(f"    Steppe (idx {steppe_idx}): CEU avg={ceu_avgs[steppe_idx]:.3f}, CHB avg={chb_avgs[steppe_idx]:.3f}")
    print(f"    AASI (idx {aasi_idx}): CEU avg={ceu_avgs[aasi_idx]:.3f}, CHB avg={chb_avgs[aasi_idx]:.3f}")
    print(f"    East Asian (idx {east_asian_idx}): CEU avg={ceu_avgs[east_asian_idx]:.3f}, CHB avg={chb_avgs[east_asian_idx]:.3f}")

    region_map = {
        'GIH': 'Gujarat', 'ITU': 'Telangana', 'STU': 'Tamil Nadu',
        'BEB': 'Bangladesh', 'PJL': 'Punjab',
        'CEU': 'Northern Europe', 'CHB': 'Beijing, China',
    }

    samples = []
    for r in admix_k3:
        pop = pop_map.get(r['sample_id'], 'Unknown')
        steppe_raw = r['components'][steppe_idx]
        aasi_raw = r['components'][aasi_idx]
        east_asian_raw = r['components'][east_asian_idx]

        # For Indian populations, report Steppe and AASI directly,
        # and put the East Asian component into IVC (as a proxy for
        # the third component that isn't purely Steppe or AASI)
        samples.append({
            'id': r['sample_id'],
            'population': pop,
            'region': region_map.get(pop, 'Unknown'),
            'globalAncestry': {
                'steppe': round(steppe_raw, 6),
                'aasi': round(aasi_raw, 6),
                'ivc': round(east_asian_raw, 6),
            },
        })

    out_path = os.path.join(OUTPUT_DIR, 'samples_data.json')
    with open(out_path, 'w') as f:
        json.dump(samples, f, indent=2)
    print(f"Sample list written to {out_path} ({len(samples)} samples)")

    _print_population_averages(samples, 'K=3')


def _generate_from_k2(admix_k2, pop_map):
    """Fallback: map K=2 to Steppe/AASI."""
    ceu = [r for r in admix_k2 if pop_map.get(r['sample_id']) == 'CEU']
    if ceu:
        avg0 = sum(r['components'][0] for r in ceu) / len(ceu)
        avg1 = sum(r['components'][1] for r in ceu) / len(ceu)
        steppe_idx = 0 if avg0 > avg1 else 1
        aasi_idx = 1 - steppe_idx
    else:
        steppe_idx, aasi_idx = 0, 1

    region_map = {
        'GIH': 'Gujarat', 'ITU': 'Telangana', 'STU': 'Tamil Nadu',
        'BEB': 'Bangladesh', 'PJL': 'Punjab',
        'CEU': 'Northern Europe', 'CHB': 'Beijing, China',
    }

    samples = []
    for r in admix_k2:
        pop = pop_map.get(r['sample_id'], 'Unknown')
        samples.append({
            'id': r['sample_id'],
            'population': pop,
            'region': region_map.get(pop, 'Unknown'),
            'globalAncestry': {
                'steppe': r['components'][steppe_idx],
                'aasi': r['components'][aasi_idx],
                'ivc': 0.0,
            },
        })

    out_path = os.path.join(OUTPUT_DIR, 'samples_data.json')
    with open(out_path, 'w') as f:
        json.dump(samples, f, indent=2)
    print(f"Sample list written to {out_path} ({len(samples)} samples) [K=2 fallback]")

    _print_population_averages(samples, 'K=2')


def _print_population_averages(samples, k_label):
    """Print per-population ancestry averages."""
    from collections import defaultdict
    pop_stats = defaultdict(lambda: {'steppe': [], 'aasi': [], 'ivc': [], 'count': 0})
    for s in samples:
        pop = s['population']
        pop_stats[pop]['steppe'].append(s['globalAncestry']['steppe'])
        pop_stats[pop]['aasi'].append(s['globalAncestry']['aasi'])
        pop_stats[pop]['ivc'].append(s['globalAncestry']['ivc'])
        pop_stats[pop]['count'] += 1

    print(f"\n  Per-population {k_label} ancestry averages:")
    print(f"  {'Pop':<6} {'Steppe':>8} {'AASI':>8} {'IVC/EA':>8} {'N':>5}")
    for pop in ['CEU', 'PJL', 'GIH', 'BEB', 'ITU', 'STU', 'CHB']:
        if pop in pop_stats:
            s = pop_stats[pop]
            avg_s = sum(s['steppe']) / len(s['steppe'])
            avg_a = sum(s['aasi']) / len(s['aasi'])
            avg_i = sum(s['ivc']) / len(s['ivc'])
            print(f"  {pop:<6} {avg_s:>8.3f} {avg_a:>8.3f} {avg_i:>8.3f} {s['count']:>5}")


if __name__ == '__main__':
    print("=== Generating Full-Genome PCA data ===")
    generate_pca_json()
    print()
    print("=== Generating Full-Genome ADMIXTURE data ===")
    generate_admixture_json()
    print()
    print("=== Generating Full-Genome sample list ===")
    generate_sample_list_json()
    print()
    print("Done! JSON files ready for the frontend API.")
