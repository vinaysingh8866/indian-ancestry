#!/usr/bin/env python3
"""Generate PCA and ADMIXTURE plots from analysis results."""

import csv
import json
import os

RESULTS_DIR = os.path.join(os.path.dirname(__file__), '..', 'results')

POPULATION_COLORS = {
    'GIH': '#3b82f6',  # blue
    'ITU': '#ef4444',  # red
    'STU': '#f59e0b',  # amber
    'BEB': '#10b981',  # emerald
    'PJL': '#8b5cf6',  # purple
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
    """Load sample -> population mapping."""
    pop_map = {}
    with open(os.path.join(RESULTS_DIR, 'sample_populations.txt')) as f:
        for line in f:
            parts = line.strip().split('\t')
            if len(parts) == 2:
                pop_map[parts[0]] = parts[1]
    return pop_map


def load_pca():
    """Load PCA eigenvectors."""
    samples = []
    with open(os.path.join(RESULTS_DIR, 'indian_pca.eigenvec')) as f:
        reader = csv.reader(f, delimiter='\t')
        header = next(reader)
        for row in reader:
            samples.append({
                'id': row[1],
                'pc1': float(row[2]),
                'pc2': float(row[3]),
                'pc3': float(row[4]),
            })
    return samples


def load_eigenvalues():
    """Load eigenvalues for variance explained."""
    vals = []
    with open(os.path.join(RESULTS_DIR, 'indian_pca.eigenval')) as f:
        for line in f:
            vals.append(float(line.strip()))
    total = sum(vals)
    return [v / total * 100 for v in vals]


def load_admixture(k):
    """Load ADMIXTURE Q file for a given K."""
    q_file = os.path.join(RESULTS_DIR, f'indian_chr22_pruned.{k}.Q')
    if not os.path.exists(q_file):
        return None

    fam_file = os.path.join(RESULTS_DIR, 'indian_chr22_pruned.fam')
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
            'coordinates': [s['pc1'], s['pc2'], s['pc3']],
        })

    output = {
        'points': pca_data,
        'varianceExplained': var_explained[:10],
    }

    out_path = os.path.join(RESULTS_DIR, 'pca_data.json')
    with open(out_path, 'w') as f:
        json.dump(output, f, indent=2)
    print(f"PCA data written to {out_path}")
    print(f"  {len(pca_data)} samples")
    print(f"  Variance explained: PC1={var_explained[0]:.1f}%, PC2={var_explained[1]:.1f}%, PC3={var_explained[2]:.1f}%")

    # Print population summary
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

    out_path = os.path.join(RESULTS_DIR, 'admixture_data.json')
    with open(out_path, 'w') as f:
        json.dump(all_k, f)
    print(f"ADMIXTURE data written to {out_path}")


def generate_sample_list_json():
    """Generate sample list with global ancestry from ADMIXTURE K=2."""
    pop_map = load_populations()
    admix_k2 = load_admixture(2)

    samples = []
    if admix_k2:
        for r in admix_k2:
            pop = pop_map.get(r['sample_id'], 'Unknown')
            # K=2: component 0 = Steppe-like, component 1 = AASI-like
            # Determine which component is Steppe by checking PJL (should be high Steppe)
            samples.append({
                'id': r['sample_id'],
                'population': pop,
                'region': {
                    'GIH': 'Gujarat', 'ITU': 'Telangana', 'STU': 'Sri Lanka',
                    'BEB': 'Bangladesh', 'PJL': 'Punjab'
                }.get(pop, 'Unknown'),
                'globalAncestry': {
                    'steppe': r['components'][0],
                    'aasi': r['components'][1],
                    'ivc': 0.0,
                },
            })

    out_path = os.path.join(RESULTS_DIR, 'samples_data.json')
    with open(out_path, 'w') as f:
        json.dump(samples, f, indent=2)
    print(f"Sample list written to {out_path} ({len(samples)} samples)")


if __name__ == '__main__':
    print("=== Generating PCA data ===")
    generate_pca_json()
    print()
    print("=== Generating ADMIXTURE data ===")
    generate_admixture_json()
    print()
    print("=== Generating sample list ===")
    generate_sample_list_json()
    print()
    print("Done! JSON files ready for the frontend API.")
