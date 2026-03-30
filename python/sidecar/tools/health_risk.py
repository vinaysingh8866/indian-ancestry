"""Health risk assessment based on genotypes and ancestry proportions."""

import json
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

HEALTH_DB_PATH = Path(__file__).parent.parent / "data" / "health_variants.json"


def load_health_database() -> dict:
    """Load the curated health variant database."""
    with open(HEALTH_DB_PATH) as f:
        return json.load(f)


def assess_health_risk(user_genotypes: dict, ancestry: dict,
                       source_freqs=None, rsid_to_idx: dict = None,
                       rsids: list = None, refs: list = None,
                       alts: list = None) -> dict:
    """Assess health risk from user genotypes and ancestry.

    Args:
        user_genotypes: {rsid: (allele1, allele2)} from consumer file
        ancestry: {'ivc': float, 'steppe': float, 'aasi': float}
        source_freqs: (n_snps, 3) source allele frequencies
        rsid_to_idx: rsid -> index mapping
        rsids: list of all rsids in reference
        refs: list of ref alleles
        alts: list of alt alleles

    Returns: categorized health risk results
    """
    db = load_health_database()
    categories = {c['id']: c for c in db.get('categories', [])}

    results = []
    category_summaries = {}

    for variant in db.get('variants', []):
        rsid = variant['rsid']
        cat_id = variant.get('category', 'other')
        gene = variant.get('gene', '')
        condition = variant.get('condition', '')
        risk_allele = variant.get('risk_allele', '')
        protective_allele = variant.get('protective_allele', '')
        interpretation = variant.get('interpretation', {})

        result = {
            'rsid': rsid,
            'gene': gene,
            'category': cat_id,
            'condition': condition,
            'risk_allele': risk_allele,
            'effect_size_or': variant.get('effect_size_or'),
            'significance': variant.get('significance', 'moderate'),
            'description': variant.get('description', ''),
        }

        # Check if user has this SNP
        if rsid in user_genotypes:
            a1, a2 = user_genotypes[rsid]
            genotype_str = a1 + a2

            # Normalize genotype order to match interpretation keys
            interp = _lookup_interpretation(genotype_str, interpretation,
                                            risk_allele, protective_allele)
            result['user_genotype'] = genotype_str
            result['source'] = 'direct'
            result['risk_level'] = interp.get('risk', 'unknown')
            result['interpretation'] = interp.get('text', '')

            # Count risk alleles
            risk_count = (1 if a1 == risk_allele else 0) + (1 if a2 == risk_allele else 0)
            result['risk_allele_count'] = risk_count

        else:
            # Ancestry-informed estimation
            result['user_genotype'] = None
            result['source'] = 'ancestry_estimated'

            if source_freqs is not None and rsid_to_idx and rsid in rsid_to_idx:
                idx = rsid_to_idx[rsid]
                ref = refs[idx]
                alt = alts[idx]

                # Get source frequencies for the risk allele
                if risk_allele == ref:
                    # Risk allele is reference
                    sf = source_freqs[idx]  # ref freq per source
                elif risk_allele == alt:
                    sf = 1.0 - source_freqs[idx]  # alt freq per source
                else:
                    sf = None

                if sf is not None:
                    # Estimated risk allele frequency for this user
                    p_risk = (ancestry['ivc'] * sf[0] +
                              ancestry['steppe'] * sf[1] +
                              ancestry['aasi'] * sf[2])
                    p_risk = max(0, min(1, p_risk))

                    result['estimated_risk_freq'] = round(float(p_risk), 4)
                    result['risk_level'] = _freq_to_risk_level(p_risk, variant)
                    result['interpretation'] = (
                        f"Based on your ancestry ({ancestry['ivc']*100:.0f}% IVC, "
                        f"{ancestry['steppe']*100:.0f}% Steppe, "
                        f"{ancestry['aasi']*100:.0f}% AASI), "
                        f"estimated risk allele frequency: {p_risk*100:.1f}%"
                    )
                else:
                    result['risk_level'] = 'unknown'
                    result['interpretation'] = 'Variant not in reference panel.'
            else:
                result['risk_level'] = 'unknown'
                result['interpretation'] = 'Variant not in reference panel.'

        # Track category summary
        if cat_id not in category_summaries:
            category_summaries[cat_id] = {'total': 0, 'elevated': 0, 'moderate': 0}
        category_summaries[cat_id]['total'] += 1
        if result['risk_level'] == 'elevated':
            category_summaries[cat_id]['elevated'] += 1
        elif result['risk_level'] == 'moderate':
            category_summaries[cat_id]['moderate'] += 1

        results.append(result)

    # Build category summaries
    cat_results = []
    for cat_id, info in categories.items():
        summary = category_summaries.get(cat_id, {'total': 0, 'elevated': 0, 'moderate': 0})
        risk_summary = 'low'
        if summary['elevated'] > 0:
            risk_summary = 'elevated'
        elif summary['moderate'] > 0:
            risk_summary = 'moderate'

        cat_results.append({
            'id': cat_id,
            'name': info.get('name', cat_id),
            'description': info.get('description', ''),
            'variant_count': summary['total'],
            'risk_summary': risk_summary,
        })

    return {
        'disclaimer': db.get('disclaimer',
                             'For educational purposes only. Not medical advice.'),
        'categories': cat_results,
        'variants': results,
    }


def _lookup_interpretation(genotype_str, interpretation, risk_allele, prot_allele):
    """Look up genotype interpretation, handling allele order."""
    # Try exact match
    if genotype_str in interpretation:
        return interpretation[genotype_str]

    # Try reversed
    reversed_gt = genotype_str[1] + genotype_str[0]
    if reversed_gt in interpretation:
        return interpretation[reversed_gt]

    # Try canonical ordering (alphabetical)
    canonical = ''.join(sorted(genotype_str))
    if canonical in interpretation:
        return interpretation[canonical]

    # Fallback: classify by risk allele count
    risk_count = genotype_str.count(risk_allele)
    if risk_count == 2:
        return {'risk': 'elevated', 'text': f'Homozygous for risk allele ({risk_allele}{risk_allele}).'}
    elif risk_count == 1:
        return {'risk': 'moderate', 'text': f'Heterozygous carrier of risk allele.'}
    else:
        return {'risk': 'typical', 'text': f'No risk alleles detected.'}


def _freq_to_risk_level(p_risk, variant):
    """Convert estimated risk allele frequency to a risk level."""
    significance = variant.get('significance', 'moderate')
    if significance == 'high' and p_risk > 0.4:
        return 'elevated'
    elif p_risk > 0.6:
        return 'elevated'
    elif p_risk > 0.3:
        return 'moderate'
    return 'typical'
