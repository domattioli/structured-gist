#!/usr/bin/env python3
"""
Outline benchmark scoring: retention (recall), precision, brevity, robustness.

Pure Python3 stdlib. Formulas: benchmarks/scoring.md. Design origin: spec-023 (private upstream).

Deterministic — identical inputs ⇒ byte-identical JSON output (SC-001).
"""

import argparse
import hashlib
import json
import sys
import os
from typing import List, Dict, Any, FrozenSet, Optional

# Constants (echoed in benchmarks/scoring.md per M8)
WEIGHTS = {'retention': 0.5, 'robustness': 0.3, 'brevity': 0.2}
THETA = 0.5
EPS = 1e-9
SCORER_VERSION = '1.0'


def _import_content_units():
    """Import content_units module (same dir as this file)."""
    module_dir = os.path.dirname(__file__)
    sys.path.insert(0, module_dir)
    import content_units
    return content_units


def _import_lint_outline():
    """Import lint_outline module (tests/ dir)."""
    tests_dir = os.path.join(os.path.dirname(__file__), '..', 'tests')
    sys.path.insert(0, tests_dir)
    import lint_outline
    return lint_outline


def _sha256(text: str) -> str:
    """Compute SHA-256 hex digest of text (UTF-8 encoded)."""
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def _round_4dp(value: float) -> float:
    """Round to 4 decimal places."""
    return round(value, 4)


def score(source_text: str, outline_text: str, theta: float = THETA,
          weights: Optional[Dict[str, float]] = None) -> Dict[str, Any]:
    """
    Score an outline against its source text.

    Returns dict with axes {retention, brevity, robustness} and composite,
    each with {status, value?, recall?, precision?, ...} fields. Full-precision
    values returned; caller rounds at serialization.

    Per spec D3–D8:
    - retention = recall; precision reported separately, never blended
    - brevity = multiset (numerator/denominator both multiset counts)
    - robustness = conformance = 1/(1+V) where V = lint violation count
    - Any ABSTAINED axis ⇒ composite ABSTAINED
    """
    if weights is None:
        weights = WEIGHTS.copy()

    content_units = _import_content_units()
    lint_outline = _import_lint_outline()

    # Initialize axis results
    axes = {}

    # Empty/whitespace outline → ALL axes ABSTAINED
    if not outline_text.strip():
        axes['retention'] = {'status': 'ABSTAINED', 'reason': 'empty-rendering'}
        axes['brevity'] = {'status': 'ABSTAINED', 'reason': 'empty-rendering'}
        axes['robustness'] = {'status': 'ABSTAINED', 'reason': 'empty-rendering'}
        composite = {'status': 'ABSTAINED', 'reason': 'empty-rendering'}
        return {
            'axes': axes,
            'composite': composite
        }

    # Extract source units (retention denominator)
    units, units_dropped = content_units.source_units(source_text)
    units_total = len(units)

    # Source < 2 units → retention+brevity ABSTAINED (robustness still scores)
    single_fact = units_total < 2
    no_source_content = units_total == 0 and units_dropped == 0

    # Retention axis (recall + precision)
    if single_fact:
        axes['retention'] = {'status': 'ABSTAINED', 'reason': 'single-fact-source'}
    elif no_source_content:
        axes['retention'] = {'status': 'ABSTAINED', 'reason': 'no-source-content'}
    else:
        # Compute source vocabulary (all tokens from all units, as set)
        source_vocab: FrozenSet[str] = frozenset()
        for _raw, unit_tokens in units:
            source_vocab = source_vocab | unit_tokens

        # Extract outline content text
        outline_content = content_units.outline_content_text(outline_text)
        outline_tokens_set = content_units.token_set(outline_content)

        # Recall: covered units / total units
        covered_count = 0
        for _raw, unit_tokens in units:
            if content_units.unit_covered(unit_tokens, outline_tokens_set, theta):
                covered_count += 1

        recall = covered_count / units_total if units_total > 0 else 0.0

        # Precision: |outline_tokens ∩ source_vocab| / |outline_tokens|
        if len(outline_tokens_set) == 0:
            # Empty outline content → recall = 0.0, precision ABSTAINED
            recall = 0.0
            axes['retention'] = {
                'status': 'SCORED',
                'value': 0.0,
                'recall': 0.0,
                'precision': {'status': 'ABSTAINED', 'reason': 'no-outline-content'},
                'units_total': units_total,
                'units_covered': 0,
                'units_dropped': units_dropped
            }
        else:
            supported = outline_tokens_set & source_vocab
            precision = len(supported) / len(outline_tokens_set)
            axes['retention'] = {
                'status': 'SCORED',
                'value': recall,
                'recall': recall,
                'precision': precision,
                'units_total': units_total,
                'units_covered': covered_count,
                'units_dropped': units_dropped
            }

    # Brevity axis (multiset counts)
    if single_fact:
        axes['brevity'] = {'status': 'ABSTAINED', 'reason': 'single-fact-source'}
    elif no_source_content:
        axes['brevity'] = {'status': 'ABSTAINED', 'reason': 'no-source-content'}
    else:
        # Outline content words: multiset count
        outline_content = content_units.outline_content_text(outline_text)
        outline_tokens_list = content_units.tokens(outline_content)
        outline_word_count = len(outline_tokens_list)

        # Source content words: multiset count of all units' tokens
        source_word_count = 0
        for _raw, unit_tokens in units:
            # unit_tokens is a frozenset; we need the multiset from the raw text
            raw_text = _raw
            source_tokens_list = content_units.tokens(raw_text)
            source_word_count += len(source_tokens_list)

        # Brevity = clamp(1 - outline/source, 0, 1)
        if source_word_count == 0:
            brevity_val = 0.0
        else:
            brevity_val = max(0.0, min(1.0, 1.0 - outline_word_count / source_word_count))

        axes['brevity'] = {
            'status': 'SCORED',
            'value': brevity_val,
            'source_words': source_word_count,
            'outline_words': outline_word_count
        }

    # Robustness axis (conformance = 1/(1+V))
    lint_module = lint_outline
    violations = lint_module.lint_text(outline_text)
    violation_count = len(violations)
    conformance = 1.0 / (1.0 + violation_count)

    axes['robustness'] = {
        'status': 'SCORED',
        'value': conformance,
        'conformance': conformance,
        'violations': violation_count
    }

    # Composite: if any axis ABSTAINED, composite ABSTAINED
    # Otherwise, weighted sum (after verifying rounding at serialization)
    if (axes['retention'].get('status') == 'ABSTAINED' or
        axes['brevity'].get('status') == 'ABSTAINED' or
        axes['robustness'].get('status') == 'ABSTAINED'):
        # At least one axis abstained (with special rule for precision field)
        reasons = []
        if axes['retention'].get('status') == 'ABSTAINED':
            reasons.append('retention: ' + axes['retention']['reason'])
        if axes['brevity'].get('status') == 'ABSTAINED':
            reasons.append('brevity: ' + axes['brevity']['reason'])
        if axes['robustness'].get('status') == 'ABSTAINED':
            reasons.append('robustness: ' + axes['robustness']['reason'])

        # Special case: precision ABSTAINED but retention is SCORED
        if (axes['retention'].get('status') == 'SCORED' and
            isinstance(axes['retention'].get('precision'), dict) and
            axes['retention']['precision'].get('status') == 'ABSTAINED'):
            # This doesn't ABSTAIN composite per D7; it's a separate field
            pass

        composite_reason = ' + '.join(reasons) if reasons else 'unknown'
        composite = {'status': 'ABSTAINED', 'reason': composite_reason}
    else:
        # All axes SCORED (retention value, not precision ABSTAINED case)
        ret_val = axes['retention'].get('value', 0.0)
        rob_val = axes['robustness'].get('value', 0.0)
        brev_val = axes['brevity'].get('value', 0.0)

        composite_val = (weights['retention'] * ret_val +
                        weights['robustness'] * rob_val +
                        weights['brevity'] * brev_val)
        composite = {
            'status': 'SCORED',
            'value': composite_val
        }

    return {
        'axes': axes,
        'composite': composite
    }


def serialize_record(source_path: str, outline_path: str, source_text: str,
                    outline_text: str, theta: float, weights: Dict[str, float],
                    score_result: Dict[str, Any]) -> Dict[str, Any]:
    """
    Build a ScoreRecord from score result, with 4-dp rounding at serialization.
    """
    record = {
        'source_sha256': _sha256(source_text),
        'outline_sha256': _sha256(outline_text),
        'outline_path': outline_path,
        'inputs': {
            'theta': theta,
            'weights': weights,
            'scorer_version': SCORER_VERSION
        },
        'axes': {},
        'composite': {}
    }

    # Serialize axes with 4-dp rounding
    for axis_name, axis_result in score_result['axes'].items():
        axis_out = {}
        if axis_result.get('status') == 'SCORED':
            axis_out['status'] = 'SCORED'
            # Round all float values
            if 'value' in axis_result:
                axis_out['value'] = _round_4dp(axis_result['value'])
            if 'recall' in axis_result:
                axis_out['recall'] = _round_4dp(axis_result['recall'])
            if 'precision' in axis_result:
                if isinstance(axis_result['precision'], dict):
                    # precision ABSTAINED
                    axis_out['precision'] = axis_result['precision']
                else:
                    axis_out['precision'] = _round_4dp(axis_result['precision'])
            if 'conformance' in axis_result:
                axis_out['conformance'] = _round_4dp(axis_result['conformance'])
            if 'units_total' in axis_result:
                axis_out['units_total'] = axis_result['units_total']
            if 'units_covered' in axis_result:
                axis_out['units_covered'] = axis_result['units_covered']
            if 'units_dropped' in axis_result:
                axis_out['units_dropped'] = axis_result['units_dropped']
            if 'source_words' in axis_result:
                axis_out['source_words'] = axis_result['source_words']
            if 'outline_words' in axis_result:
                axis_out['outline_words'] = axis_result['outline_words']
            if 'violations' in axis_result:
                axis_out['violations'] = axis_result['violations']
        else:
            # ABSTAINED
            axis_out['status'] = 'ABSTAINED'
            axis_out['reason'] = axis_result['reason']

        record['axes'][axis_name] = axis_out

    # Serialize composite with 4-dp rounding
    if score_result['composite'].get('status') == 'SCORED':
        record['composite']['status'] = 'SCORED'
        record['composite']['value'] = _round_4dp(score_result['composite']['value'])
    else:
        record['composite']['status'] = 'ABSTAINED'
        record['composite']['reason'] = score_result['composite']['reason']

    return record


def compute_verdicts(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Compute verdicts for 2+ outlines: per axis + composite.
    Winner = max value among SCORED (full precision before rounding).
    |a-b| < EPS → tie.
    """
    if len(records) < 2:
        return {}

    # Extract full-precision values from original score results (not from records)
    # For now, we'll compute based on the records; caller must pass both score results and records
    # Actually, we need the full-precision values, not rounded ones
    # This is a design issue: we serialize rounded, but need full precision for verdicts
    # Solution: pass both score_results and records, or recompute from records
    # For now, store full-precision in each record for verdict computation
    # Actually per spec D7: "winner/tie comparison happens on full precision first"
    # So we need to pass full-precision values
    # Let me revise: the score() function returns full precision; we'll store both in records
    return {}


def main():
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description='Score nested-notes outlines against source text.'
    )
    parser.add_argument('--source', type=str, required=True,
                       help='Source markdown file path')
    parser.add_argument('--outline', type=str, action='append', dest='outlines',
                       help='Outline label=path (repeatable, ≥1 required)')
    parser.add_argument('--weights', type=str, default=None,
                       help='Weights as retention,robustness,brevity (must sum to 1.0±1e-9)')
    parser.add_argument('--theta', type=float, default=THETA,
                       help=f'Coverage threshold (default {THETA})')
    parser.add_argument('--json', type=str, default=None,
                       help='Output JSON file path')
    parser.add_argument('--quiet', action='store_true',
                       help='Suppress human-readable table output')

    args = parser.parse_args()

    # Validate outlines
    if not args.outlines or len(args.outlines) == 0:
        sys.stderr.write('Error: at least one --outline label=path required\n')
        sys.exit(2)

    # Parse weights
    weights = WEIGHTS.copy()
    if args.weights:
        try:
            parts = args.weights.split(',')
            if len(parts) != 3:
                raise ValueError('need 3 weights')
            w_ret, w_rob, w_brev = [float(x) for x in parts]
            total = w_ret + w_rob + w_brev
            if not abs(total - 1.0) <= 1e-9 or min(w_ret, w_rob, w_brev) < 0:  # `not <=` also catches nan
                sys.stderr.write(f'Error: weights sum to {total}, must be 1.0±1e-9 with none negative\n')
                sys.exit(2)
            weights = {
                'retention': w_ret,
                'robustness': w_rob,
                'brevity': w_brev
            }
        except (ValueError, IndexError) as e:
            sys.stderr.write(f'Error: bad weights format: {e}\n')
            sys.exit(2)

    # Read source
    try:
        with open(args.source, 'r', encoding='utf-8') as f:
            source_text = f.read()
    except Exception as e:
        sys.stderr.write(f'Error: failed to read source {args.source}: {e}\n')
        sys.exit(2)

    # Parse and read outlines
    outlines = {}  # label -> (path, text)
    for outline_arg in args.outlines:
        parts = outline_arg.split('=', 1)  # Split on FIRST '=' only
        if len(parts) != 2:
            sys.stderr.write(f'Error: outline must be label=path: {outline_arg}\n')
            sys.exit(2)
        label, path = parts
        if label in outlines:
            sys.stderr.write(f'Error: outline label used twice: {label}\n')
            sys.exit(2)
        try:
            with open(path, 'r', encoding='utf-8') as f:
                outline_text = f.read()
            outlines[label] = (path, outline_text)
        except Exception as e:
            sys.stderr.write(f'Error: failed to read outline {path}: {e}\n')
            sys.exit(2)

    # Score all outlines (full precision, not rounded)
    full_precision_results = {}  # label -> score result (full precision)
    records = []  # serialized records (rounded)

    for label, (path, outline_text) in outlines.items():
        score_result = score(source_text, outline_text, args.theta, weights)
        full_precision_results[label] = score_result

        record = serialize_record(args.source, path, source_text, outline_text,
                                 args.theta, weights, score_result)
        records.append(record)

    # Compute verdicts (per-axis + composite) for 2+ outlines
    verdicts = {}
    if len(records) >= 2:
        verdicts = _compute_verdicts_from_results(full_precision_results, outlines.keys())

    # Build JSON output
    json_output = {
        'records': records,
        'verdicts': verdicts
    }

    # Write JSON if requested
    if args.json:
        try:
            with open(args.json, 'w', encoding='utf-8') as f:
                json.dump(json_output, f, sort_keys=True, indent=2, ensure_ascii=False)
                f.write('\n')
        except Exception as e:
            sys.stderr.write(f'Error: failed to write JSON {args.json}: {e}\n')
            sys.exit(2)

    # Print human table (unless --quiet)
    if not args.quiet:
        _print_human_table(labels=list(outlines.keys()), full_precision_results=full_precision_results,
                          verdicts=verdicts)

    sys.exit(0)


def _compute_verdicts_from_results(full_precision_results: Dict[str, Dict[str, Any]],
                                   labels) -> Dict[str, Any]:
    """
    Compute verdicts from full-precision score results.
    """
    verdicts_dict = {}

    # Axis verdicts
    for axis_name in ['retention', 'brevity', 'robustness']:
        # Collect all SCORED values for this axis
        scored_vals = []
        for label in labels:
            result = full_precision_results[label]
            axis_result = result['axes'].get(axis_name, {})
            if axis_result.get('status') == 'SCORED':
                val = axis_result.get('value')
                if val is not None:
                    scored_vals.append((label, val))

        if len(scored_vals) < 2:
            # Can't compare if < 2 SCORED
            continue

        scored_vals_sorted = sorted(scored_vals, key=lambda x: x[1], reverse=True)
        max_val = scored_vals_sorted[0][1]
        winners = [label for label, val in scored_vals if abs(val - max_val) < EPS]

        if len(winners) > 1:
            verdicts_dict[axis_name] = {'result': 'tie', 'labels': sorted(winners)}
        else:
            verdicts_dict[axis_name] = {'result': 'winner', 'label': winners[0]}

    # Composite verdict
    scored_composites = []
    for label in labels:
        result = full_precision_results[label]
        composite = result['composite']
        if composite.get('status') == 'SCORED':
            val = composite.get('value')
            if val is not None:
                scored_composites.append((label, val))

    if len(scored_composites) >= 2:
        scored_composites_sorted = sorted(scored_composites, key=lambda x: x[1], reverse=True)
        max_val = scored_composites_sorted[0][1]
        winners = [label for label, val in scored_composites if abs(val - max_val) < EPS]

        if len(winners) > 1:
            verdicts_dict['composite'] = {'result': 'tie', 'labels': sorted(winners)}
        else:
            verdicts_dict['composite'] = {'result': 'winner', 'label': winners[0]}

    return verdicts_dict


def _print_human_table(labels, full_precision_results: Dict[str, Dict[str, Any]],
                      verdicts: Dict[str, Any]):
    """Print human-readable table: axis rows × outline columns."""
    # Print header with outline labels
    header = "Axis".ljust(15) + " | " + " | ".join(label.ljust(12) for label in labels)
    print(header)
    print("-" * len(header))

    # Print per-axis rows
    for axis_name in ['retention', 'brevity', 'robustness']:
        row_parts = [axis_name.ljust(15)]
        for label in labels:
            result = full_precision_results[label]
            axis_result = result['axes'].get(axis_name, {})
            if axis_result.get('status') == 'SCORED':
                val = _round_4dp(axis_result['value'])
                row_parts.append(f"{val:.4f}".ljust(12))
            else:
                reason = axis_result.get('reason', 'unknown')
                row_parts.append(f"ABSTAINED({reason})".ljust(12))
        print(" | ".join(row_parts))

        # Print winner/tie line if 2+ outlines
        if len(labels) >= 2 and axis_name in verdicts:
            verdict_info = verdicts[axis_name]
            if verdict_info['result'] == 'tie':
                winner_str = f"TIE: {', '.join(verdict_info['labels'])}"
            else:
                winner_str = f"Winner: {verdict_info['label']}"
            print(f"{''.ljust(15)} | {winner_str}")

    print()

    # Print composite row
    row_parts = ['composite'.ljust(15)]
    for label in labels:
        result = full_precision_results[label]
        composite = result['composite']
        if composite.get('status') == 'SCORED':
            val = _round_4dp(composite['value'])
            row_parts.append(f"{val:.4f}".ljust(12))
        else:
            reason = composite.get('reason', 'unknown')
            row_parts.append(f"ABSTAINED({reason})".ljust(12))
    print(" | ".join(row_parts))

    # Print composite verdict
    if len(labels) >= 2 and 'composite' in verdicts:
        verdict_info = verdicts['composite']
        if verdict_info['result'] == 'tie':
            winner_str = f"TIE: {', '.join(verdict_info['labels'])}"
        else:
            winner_str = f"Winner: {verdict_info['label']}"
        print(f"{''.ljust(15)} | {winner_str}")


if __name__ == '__main__':
    main()
