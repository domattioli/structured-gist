#!/usr/bin/env python3
"""
Weight-sensitivity analysis over nested-notes comparison report.

Determines how different weight choices (retention, robustness, brevity)
affect verdicts (promote/iterate/shelve kg vs. direct) across the corpus.

Pure stdlib, deterministic, no randomness. Spec: benchmarks/scoring.md.
"""

import argparse
import json
import os
import sys
from typing import Dict, Any, List, Tuple

EPS = 1e-9
MIN_STEP = 0.001


def load_report(path: str) -> Dict[str, Any]:
    """Load and parse comparison report JSON."""
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def get_paired_records(report: Dict[str, Any]) -> Tuple[List[str], Dict[str, Tuple[Dict, Dict]]]:
    """
    Extract paired records (source_ids where both direct and kg modes have all axes SCORED).

    Returns: (paired_source_ids sorted, {source_id: (direct_record, kg_record)})
    """
    records = report.get('records', [])
    by_source = {}  # source_id -> {mode -> record}

    for rec in records:
        source_id = rec.get('source_id')
        mode = rec.get('mode')
        axes = rec.get('axes', {})

        # Check all three axes are SCORED
        all_scored = all(
            axes.get(ax, {}).get('status') == 'SCORED'
            for ax in ['brevity', 'retention', 'robustness']
        )

        if all_scored:
            if source_id not in by_source:
                by_source[source_id] = {}
            by_source[source_id][mode] = rec

    # Filter to source_ids with both modes
    paired = {}
    for source_id, modes_dict in by_source.items():
        if 'direct' in modes_dict and 'kg' in modes_dict:
            paired[source_id] = (modes_dict['direct'], modes_dict['kg'])

    paired_ids = sorted(paired.keys())
    return paired_ids, paired


def generate_weight_grid(step: float) -> List[Tuple[float, float, float]]:
    """
    Generate all (w_ret, w_rob, w_brev) triples where each ∈ [0.05, 0.9],
    they sum to 1.0±1e-9, in sorted order, no duplicates.
    """
    triples = set()
    min_w = 0.05
    max_w = 0.9

    # Iterate w_ret, w_rob; compute w_brev
    w_ret = min_w
    while w_ret <= max_w + EPS:
        w_rob = min_w
        while w_rob <= max_w + EPS:
            # Compute w_brev such that sum = 1.0
            w_brev = round(1.0 - w_ret - w_rob, 10)

            # Check bounds and sum constraint
            if (min_w - EPS <= w_brev <= max_w + EPS and
                abs(w_ret + w_rob + w_brev - 1.0) < EPS):
                triples.add((round(w_ret, 10), round(w_rob, 10), w_brev))

            w_rob = round(w_rob + step, 10)
        w_ret = round(w_ret + step, 10)

    return sorted(triples)


def compute_composite(record: Dict[str, Any],
                     w_ret: float, w_rob: float, w_brev: float) -> float:
    """Compute composite = w_ret*retention + w_rob*robustness + w_brev*brevity."""
    axes = record.get('axes', {})
    ret_val = axes.get('retention', {}).get('value', 0.0)
    rob_val = axes.get('robustness', {}).get('value', 0.0)
    brev_val = axes.get('brevity', {}).get('value', 0.0)
    return w_ret * ret_val + w_rob * rob_val + w_brev * brev_val


def compute_composite_excl(record: Dict[str, Any],
                           w_ret: float, w_brev: float) -> float:
    """
    Compute composite excluding robustness (conformance).
    Renormalize: excl_weights = (w_ret, w_brev) / (w_ret + w_brev).
    composite_excl = that weighted mean of retention and brevity.
    """
    axes = record.get('axes', {})
    ret_val = axes.get('retention', {}).get('value', 0.0)
    brev_val = axes.get('brevity', {}).get('value', 0.0)

    denom = w_ret + w_brev
    if denom < EPS:
        return 0.0
    return (w_ret * ret_val + w_brev * brev_val) / denom


def compute_verdict(delta: float, band: float) -> str:
    """
    delta >= +band → 'promote'
    delta <= -band → 'shelve'
    else → 'iterate'
    """
    if delta >= band:
        return 'promote'
    elif delta <= -band:
        return 'shelve'
    else:
        return 'iterate'


def sweep_weights(paired_ids: List[str],
                 paired: Dict[str, Tuple[Dict, Dict]],
                 triples: List[Tuple[float, float, float]],
                 band: float) -> List[Dict[str, Any]]:
    """Compute scores and verdicts for all weight triples."""
    results = []

    for w_ret, w_rob, w_brev in triples:
        # Collect per-record composites for each mode
        direct_composites = []
        kg_composites = []
        direct_composites_excl = []
        kg_composites_excl = []

        for source_id in paired_ids:
            direct_rec, kg_rec = paired[source_id]

            # Full composite
            direct_composites.append(
                compute_composite(direct_rec, w_ret, w_rob, w_brev)
            )
            kg_composites.append(
                compute_composite(kg_rec, w_ret, w_rob, w_brev)
            )

            # Excluded composite
            direct_composites_excl.append(
                compute_composite_excl(direct_rec, w_ret, w_brev)
            )
            kg_composites_excl.append(
                compute_composite_excl(kg_rec, w_ret, w_brev)
            )

        # Paired means
        n = len(direct_composites)
        mean_direct = sum(direct_composites) / n if n > 0 else 0.0
        mean_kg = sum(kg_composites) / n if n > 0 else 0.0
        mean_direct_excl = sum(direct_composites_excl) / n if n > 0 else 0.0
        mean_kg_excl = sum(kg_composites_excl) / n if n > 0 else 0.0

        # Deltas and verdicts
        delta_full = mean_kg - mean_direct
        delta_excl = mean_kg_excl - mean_direct_excl
        verdict_full = compute_verdict(delta_full, band)
        verdict_excl = compute_verdict(delta_excl, band)

        results.append({
            'weights': (w_ret, w_rob, w_brev),
            'delta_full': delta_full,
            'delta_excl': delta_excl,
            'verdict_full': verdict_full,
            'verdict_excl': verdict_excl,
        })

    return results


def main():
    parser = argparse.ArgumentParser(
        description='Weight-sensitivity analysis for nested-notes benchmark comparison.'
    )
    parser.add_argument('--report', type=str, default=None,
                       help='Path to comparison report (default: reports/comparison-v0.4.0.json in script dir)')
    parser.add_argument('--step', type=float, default=0.05,
                       help=f'Weight grid step size, at least {MIN_STEP} (default 0.05)')
    parser.add_argument('--band', type=float, default=0.05,
                       help='Verdict decision band size (default 0.05)')
    parser.add_argument('--json', action='store_true',
                       help='Output full grid as JSON to stdout instead of text report')

    args = parser.parse_args()

    # Resolve report path
    if args.report is None:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        args.report = os.path.join(script_dir, 'reports', 'comparison-v0.4.0.json')

    # Load report
    try:
        report = load_report(args.report)
    except Exception as e:
        sys.stderr.write(f'Error: failed to load report {args.report}: {e}\n')
        sys.exit(1)

    # Extract paired records
    paired_ids, paired = get_paired_records(report)
    paired_n = len(paired_ids)

    # Generate weight grid
    # Zero, or a step the grid's rounding drops, never reaches the end. "not" also catches nan.
    if not args.step >= MIN_STEP:
        parser.error(f'--step must be at least {MIN_STEP}, got {args.step}')
    triples = generate_weight_grid(args.step)

    # Sweep and compute
    results = sweep_weights(paired_ids, paired, triples, args.band)

    # Output
    if args.json:
        # Full grid as JSON
        output = []
        for r in results:
            output.append({
                'weights': r['weights'],
                'delta_excl': round(r['delta_excl'], 4),
                'verdict_excl': r['verdict_excl'],
                'delta_full': round(r['delta_full'], 4),
                'verdict_full': r['verdict_full'],
            })
        print(json.dumps(output, indent=2))
    else:
        # Text report
        print(f"Report: {args.report}")
        print(f"Step: {args.step}, Band: {args.band}, Paired n: {paired_n}")
        print()

        # Summary counts
        verdicts_excl = [r['verdict_excl'] for r in results]
        verdicts_full = [r['verdict_full'] for r in results]

        promote_excl = sum(1 for v in verdicts_excl if v == 'promote')
        iterate_excl = sum(1 for v in verdicts_excl if v == 'iterate')
        shelve_excl = sum(1 for v in verdicts_excl if v == 'shelve')

        promote_full = sum(1 for v in verdicts_full if v == 'promote')
        iterate_full = sum(1 for v in verdicts_full if v == 'iterate')
        shelve_full = sum(1 for v in verdicts_full if v == 'shelve')

        total = len(results)
        print(f"Excluded-conformance: {promote_excl} promote, {iterate_excl} iterate, {shelve_excl} shelve of {total}")
        print(f"Full-composite: {promote_full} promote, {iterate_full} iterate, {shelve_full} shelve of {total}")
        print()

        # Current triple (0.5, 0.3, 0.2) and its verdict
        current_triple = (0.5, 0.3, 0.2)
        current_result = None
        current_verdict_excl = None

        for r in results:
            if (abs(r['weights'][0] - current_triple[0]) < EPS and
                abs(r['weights'][1] - current_triple[1]) < EPS and
                abs(r['weights'][2] - current_triple[2]) < EPS):
                current_result = r
                current_verdict_excl = r['verdict_excl']
                break

        if current_result:
            print(f"Current triple {current_triple}: delta_excl={current_result['delta_excl']:+.4f}, verdict={current_verdict_excl} (ratified)")
            print()

        # Find flip-boundary triples (verdict differs from current)
        if current_verdict_excl:
            flips = [r for r in results if r['verdict_excl'] != current_verdict_excl]
            # Sort by |delta_excl|
            flips.sort(key=lambda r: abs(r['delta_excl']))

            if flips:
                print(f"Flip-boundary triples (verdict != '{current_verdict_excl}'):")
                print()
                print("  w_ret  w_rob  w_brev  delta_excl verdict_excl delta_full verdict_full")
                for r in flips[:20]:
                    w_ret, w_rob, w_brev = r['weights']
                    print(f"  {w_ret:.2f}   {w_rob:.2f}   {w_brev:.2f}    "
                          f"{r['delta_excl']:+.4f}     {r['verdict_excl']:<8}  "
                          f"{r['delta_full']:+.4f}     {r['verdict_full']:<8}")
                print()

        # Min/max delta_excl
        min_result = min(results, key=lambda r: r['delta_excl'])
        max_result = max(results, key=lambda r: r['delta_excl'])

        print(f"Min delta_excl: {min_result['delta_excl']:+.4f} at {min_result['weights']}")
        print(f"Max delta_excl: {max_result['delta_excl']:+.4f} at {max_result['weights']}")


if __name__ == '__main__':
    main()
