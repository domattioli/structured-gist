#!/usr/bin/env python3
"""
Corpus comparison: score all entries × renderings, aggregate, compute verdict.

Formulas: benchmarks/scoring.md. Design origin: spec-023 (private upstream).

Deterministic — identical inputs ⇒ byte-identical JSON output (SC-001).
"""

import argparse
import json
import sys
import os
from pathlib import Path
from typing import List, Dict, Any, Tuple, Optional
import hashlib

# Import score_outline for scoring
sys.path.insert(0, os.path.dirname(__file__))
import score_outline


def _sha256(text: str) -> str:
    """Compute SHA-256 hex digest of text."""
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def _round_4dp(value: float) -> float:
    """Round to 4 decimal places."""
    return round(value, 4)


def load_corpus(corpus_path: str) -> List[Dict[str, Any]]:
    """Load and parse corpus.json."""
    with open(corpus_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def score_entry(entry_id: str, source_path: str, mode: str, outline_path: str,
                theta: float, weights: Dict[str, float]) -> Dict[str, Any]:
    """
    Score one (entry × mode) pair. Returns record dict with full-precision values.
    """
    # Read source and outline
    with open(source_path, 'r', encoding='utf-8') as f:
        source_text = f.read()
    with open(outline_path, 'r', encoding='utf-8') as f:
        outline_text = f.read()

    # Score via score_outline
    score_result = score_outline.score(source_text, outline_text, theta, weights)

    # Compute composite_excl_conformance if both retention and brevity SCORED
    composite_excl_conformance = None
    ret_status = score_result['axes']['retention'].get('status')
    brev_status = score_result['axes']['brevity'].get('status')
    if ret_status == 'SCORED' and brev_status == 'SCORED':
        ret_val = score_result['axes']['retention']['value']
        brev_val = score_result['axes']['brevity']['value']
        # Renormalized weights: 5/7 for retention, 2/7 for brevity
        composite_excl_conformance = (5.0/7.0) * ret_val + (2.0/7.0) * brev_val

    # Build record (using full precision, not rounded)
    record = {
        'source_id': entry_id,
        'mode': mode,
        'outline_path': outline_path,
        'inputs': {
            'theta': theta,
            'weights': weights,
            'scorer_version': score_outline.SCORER_VERSION
        },
        'axes': {},
        'composite': {},
    }
    if composite_excl_conformance is not None:
        record['composite_excl_conformance'] = composite_excl_conformance

    # Serialize axes (with full precision in the record, we'll round at JSON output time)
    for axis_name, axis_result in score_result['axes'].items():
        axis_out = {}
        if axis_result.get('status') == 'SCORED':
            axis_out['status'] = 'SCORED'
            if 'value' in axis_result:
                axis_out['value'] = axis_result['value']
            if 'recall' in axis_result:
                axis_out['recall'] = axis_result['recall']
            if 'precision' in axis_result:
                if isinstance(axis_result['precision'], dict):
                    axis_out['precision'] = axis_result['precision']
                else:
                    axis_out['precision'] = axis_result['precision']
            if 'conformance' in axis_result:
                axis_out['conformance'] = axis_result['conformance']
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
            axis_out['status'] = 'ABSTAINED'
            axis_out['reason'] = axis_result['reason']

        record['axes'][axis_name] = axis_out

    # Serialize composite
    if score_result['composite'].get('status') == 'SCORED':
        record['composite']['status'] = 'SCORED'
        record['composite']['value'] = score_result['composite']['value']
    else:
        record['composite']['status'] = 'ABSTAINED'
        record['composite']['reason'] = score_result['composite']['reason']

    return record


def load_kg_meta(renderings_dir: str, entry_id: str) -> Optional[int]:
    """
    Load kg.meta.json sidecar if present. Returns retries count or None.
    """
    meta_path = Path(renderings_dir) / entry_id / 'kg.meta.json'
    if meta_path.exists():
        with open(meta_path, 'r', encoding='utf-8') as f:
            meta = json.load(f)
            return meta.get('retries')
    return None


def read_skip_reason(skip_path: str) -> str:
    """Read the skip reason from a .SKIPPED sentinel file."""
    with open(skip_path, 'r', encoding='utf-8') as f:
        return f.read().strip()


def process_corpus(corpus_path: str, renderings_dir: str, weights: Dict[str, float],
                   theta: float) -> Tuple[List[Dict[str, Any]], Dict[str, Optional[int]],
                                          Dict[str, List[str]]]:
    """
    Process all corpus entries, score all (entry × mode) pairs.
    Returns (records, retries_dict, normalizations_dict).

    Exit with code 2 and stderr message if any required rendering is missing.
    """
    corpus = load_corpus(corpus_path)
    records = []
    retries = {}  # entry_id -> retries count (or None if no sidecar)
    normalizations = {}  # entry_id -> list of normalization descriptions

    corpus_dir = os.path.dirname(corpus_path)

    for entry in corpus:
        entry_id = entry['id']
        source_rel = entry['source']
        source_path = os.path.join(corpus_dir, source_rel)

        # Check both modes: direct and kg
        modes = ['direct', 'kg']
        for mode in modes:
            rendering_dir = Path(renderings_dir) / entry_id
            rendering_path = rendering_dir / f'{mode}.md'
            skip_path = rendering_dir / f'{mode}.SKIPPED'

            if skip_path.exists():
                # Mode declined: ABSTAINED:mode-declined
                _reason = read_skip_reason(skip_path)
                record = {
                    'source_id': entry_id,
                    'mode': mode,
                    'outline_path': str(skip_path),
                    'inputs': {
                        'theta': theta,
                        'weights': weights,
                        'scorer_version': score_outline.SCORER_VERSION
                    },
                    'axes': {
                        'retention': {'status': 'ABSTAINED', 'reason': 'mode-declined'},
                        'brevity': {'status': 'ABSTAINED', 'reason': 'mode-declined'},
                        'robustness': {'status': 'ABSTAINED', 'reason': 'mode-declined'},
                    },
                    'composite': {'status': 'ABSTAINED', 'reason': 'mode-declined'},
                    'composite_excl_conformance': None,
                }
                records.append(record)
            elif rendering_path.exists():
                # Score the rendering
                record = score_entry(entry_id, source_path, mode, str(rendering_path),
                                    theta, weights)
                records.append(record)
            else:
                # Missing rendering without sentinel: error
                sys.stderr.write(f'E_MISSING_RENDERING {entry_id} {mode}\n')
                sys.exit(2)

        # Load kg.meta.json if present
        kg_meta_retries = load_kg_meta(renderings_dir, entry_id)
        retries[entry_id] = kg_meta_retries

        # Load normalizations if stored (for now, empty list as placeholder)
        normalizations[entry_id] = []

    return records, retries, normalizations


def round_record(record: Dict[str, Any]) -> Dict[str, Any]:
    """
    Deep copy record and round all float values to 4 decimal places.
    """
    def round_value(v):
        if isinstance(v, float):
            return _round_4dp(v)
        elif isinstance(v, dict):
            return {k: round_value(vv) for k, vv in v.items()}
        elif isinstance(v, list):
            return [round_value(vv) for vv in v]
        else:
            return v

    return round_value(record)


def compute_aggregates(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Compute paired aggregation: mean/median/wins/ties per mode per axis.

    Paired = entries where EVERY compared mode's composite is SCORED.
    For 2 modes (direct, kg): an entry is paired iff both have composite SCORED.
    """
    # Group records by source_id
    by_entry = {}
    for record in records:
        entry_id = record['source_id']
        if entry_id not in by_entry:
            by_entry[entry_id] = {}
        mode = record['mode']
        by_entry[entry_id][mode] = record

    # Identify paired entries (both modes have composite SCORED)
    paired_entries = []
    unpaired_entries = []
    for entry_id, modes_dict in sorted(by_entry.items()):
        all_modes_scored = True
        for mode in ['direct', 'kg']:
            if mode not in modes_dict:
                all_modes_scored = False
                break
            record = modes_dict[mode]
            if record['composite'].get('status') != 'SCORED':
                all_modes_scored = False
                break
        if all_modes_scored:
            paired_entries.append(entry_id)
        else:
            unpaired_entries.append(entry_id)

    paired_n = len(paired_entries)

    # Compute per-mode aggregates (only over paired entries)
    aggregates = {}
    for mode in ['direct', 'kg']:
        mode_agg = {
            'retention': {'mean': None, 'median': None, 'wins': 0, 'ties': 0},
            'brevity': {'mean': None, 'median': None, 'wins': 0, 'ties': 0},
            'robustness': {'mean': None, 'median': None, 'wins': 0, 'ties': 0},
            'composite': {'mean': None, 'median': None, 'wins': 0, 'ties': 0},
            'composite_excl_conformance': {'mean': None, 'median': None},
        }

        # Collect full-precision values for paired entries
        paired_records = []
        for entry_id in paired_entries:
            if mode in by_entry[entry_id]:
                paired_records.append(by_entry[entry_id][mode])

        # Compute means and medians per axis
        for axis in ['retention', 'brevity', 'robustness', 'composite']:
            values = []
            for record in paired_records:
                axis_result = record['axes'].get(axis) if axis != 'composite' else record['composite']
                if axis_result.get('status') == 'SCORED':
                    val = axis_result.get('value')
                    if val is not None:
                        values.append(val)

            if values:
                mean_val = sum(values) / len(values)
                sorted_vals = sorted(values)
                if len(sorted_vals) % 2 == 0:
                    median_val = (sorted_vals[len(sorted_vals)//2 - 1] + sorted_vals[len(sorted_vals)//2]) / 2.0
                else:
                    median_val = sorted_vals[len(sorted_vals)//2]
                mode_agg[axis]['mean'] = mean_val
                mode_agg[axis]['median'] = median_val

        # Compute composite_excl_conformance mean/median
        excl_values = []
        for record in paired_records:
            excl_val = record.get('composite_excl_conformance')
            if excl_val is not None:
                excl_values.append(excl_val)

        if excl_values:
            excl_mean = sum(excl_values) / len(excl_values)
            sorted_excl = sorted(excl_values)
            if len(sorted_excl) % 2 == 0:
                excl_median = (sorted_excl[len(sorted_excl)//2 - 1] + sorted_excl[len(sorted_excl)//2]) / 2.0
            else:
                excl_median = sorted_excl[len(sorted_excl)//2]
            mode_agg['composite_excl_conformance']['mean'] = excl_mean
            mode_agg['composite_excl_conformance']['median'] = excl_median

        aggregates[mode] = mode_agg

    # Compute wins/ties (full-precision comparison)
    for axis in ['retention', 'brevity', 'robustness', 'composite']:
        direct_values = []
        kg_values = []

        for entry_id in paired_entries:
            if 'direct' in by_entry[entry_id]:
                direct_record = by_entry[entry_id]['direct']
                axis_result = direct_record['axes'].get(axis) if axis != 'composite' else direct_record['composite']
                if axis_result.get('status') == 'SCORED':
                    direct_values.append((entry_id, axis_result.get('value')))

            if 'kg' in by_entry[entry_id]:
                kg_record = by_entry[entry_id]['kg']
                axis_result = kg_record['axes'].get(axis) if axis != 'composite' else kg_record['composite']
                if axis_result.get('status') == 'SCORED':
                    kg_values.append((entry_id, axis_result.get('value')))

        # Count wins/ties
        for entry_id, direct_val in direct_values:
            kg_val = next((v for eid, v in kg_values if eid == entry_id), None)
            if kg_val is not None:
                if abs(direct_val - kg_val) < 1e-9:
                    aggregates['direct'][axis]['ties'] += 1
                    aggregates['kg'][axis]['ties'] += 1
                elif direct_val > kg_val:
                    aggregates['direct'][axis]['wins'] += 1
                else:
                    aggregates['kg'][axis]['wins'] += 1

    # Count abstentions per mode
    abstain_counts = {}
    for mode in ['direct', 'kg']:
        abstain_counts[mode] = {}
        for record in records:
            if record['mode'] == mode:
                for axis in ['retention', 'brevity', 'robustness']:
                    axis_result = record['axes'][axis]
                    if axis_result.get('status') == 'ABSTAINED':
                        reason = axis_result.get('reason', 'unknown')
                        key = f'{axis}:{reason}'
                        if key not in abstain_counts[mode]:
                            abstain_counts[mode][key] = 0
                        abstain_counts[mode][key] += 1

    return {
        'paired_n': paired_n,
        'per_mode': aggregates,
        'abstain_counts': abstain_counts,
        'unpaired_entries': unpaired_entries,
    }


def compute_verdict(aggregates: Dict[str, Any]) -> Dict[str, Any]:
    """
    Compute verdict: per-axis winner/tie, overall, recommendation.

    Recommendation rule (§3.5 BL-3):
    - delta = mean_excl(kg) - mean_excl(direct) over paired entries
    - promote iff delta >= 0.05 AND paired_n >= 15
    - shelve iff delta <= -0.05
    - else iterate
    """
    verdict = {}

    # Per-axis winners
    for axis in ['retention', 'brevity', 'robustness']:
        direct_mean = aggregates['per_mode']['direct'][axis]['mean']
        kg_mean = aggregates['per_mode']['kg'][axis]['mean']

        if direct_mean is None or kg_mean is None:
            verdict[f'{axis}_winner'] = None
        elif abs(direct_mean - kg_mean) < 1e-9:
            verdict[f'{axis}_winner'] = 'tie'
        elif kg_mean > direct_mean:
            verdict[f'{axis}_winner'] = 'kg'
        else:
            verdict[f'{axis}_winner'] = 'direct'

    # Composite (full weight)
    direct_composite = aggregates['per_mode']['direct']['composite']['mean']
    kg_composite = aggregates['per_mode']['kg']['composite']['mean']

    if direct_composite is None or kg_composite is None:
        verdict['overall'] = None
    elif abs(direct_composite - kg_composite) < 1e-9:
        verdict['overall'] = 'tie'
    elif kg_composite > direct_composite:
        verdict['overall'] = 'kg'
    else:
        verdict['overall'] = 'direct'

    # Composite excl conformance
    direct_excl = aggregates['per_mode']['direct']['composite_excl_conformance']['mean']
    kg_excl = aggregates['per_mode']['kg']['composite_excl_conformance']['mean']

    if direct_excl is None or kg_excl is None:
        verdict['overall_excl_conformance'] = None
    elif abs(direct_excl - kg_excl) < 1e-9:
        verdict['overall_excl_conformance'] = 'tie'
    elif kg_excl > direct_excl:
        verdict['overall_excl_conformance'] = 'kg'
    else:
        verdict['overall_excl_conformance'] = 'direct'

    # Recommendation rule
    paired_n = aggregates['paired_n']
    if direct_excl is None or kg_excl is None:
        recommendation = 'iterate'
        rationale = 'Insufficient data for comparison.'
    else:
        delta = kg_excl - direct_excl
        if delta >= 0.05 and paired_n >= 15:
            recommendation = 'promote'
            rationale = f'KG outline approach shows {_round_4dp(delta):.4f} improvement (Δ={_round_4dp(delta):.4f}, paired_n={paired_n} ≥ 15).'
        elif delta <= -0.05:
            recommendation = 'shelve'
            rationale = f'Direct outline approach demonstrates {_round_4dp(abs(delta)):.4f} advantage (Δ={_round_4dp(delta):.4f}).'
        else:
            recommendation = 'iterate'
            rationale = f'Results within tolerance margin (Δ={_round_4dp(delta):.4f}, paired_n={paired_n}).'

    verdict['recommendation'] = recommendation
    verdict['rationale'] = rationale

    return verdict


def build_json_output(records: List[Dict[str, Any]], aggregates: Dict[str, Any],
                      verdict: Dict[str, Any], retries: Dict[str, Optional[int]],
                      normalizations: Dict[str, List[str]], weights: Dict[str, float],
                      theta: float) -> Dict[str, Any]:
    """
    Build the final JSON output structure.
    """
    # Round all records
    rounded_records = [round_record(r) for r in records]

    # Round aggregate values
    def round_agg(agg_dict):
        if agg_dict is None:
            return None
        if isinstance(agg_dict, dict):
            return {k: round_agg(v) for k, v in agg_dict.items()}
        elif isinstance(agg_dict, float):
            return _round_4dp(agg_dict)
        else:
            return agg_dict

    rounded_aggregates = {}
    for mode, mode_agg in aggregates['per_mode'].items():
        rounded_aggregates[mode] = {}
        for axis, axis_agg in mode_agg.items():
            rounded_aggregates[mode][axis] = round_agg(axis_agg)
    rounded_aggregates['paired_n'] = aggregates['paired_n']
    rounded_aggregates['abstain_counts'] = aggregates['abstain_counts']
    rounded_aggregates['unpaired_entries'] = aggregates['unpaired_entries']

    # Round verdict values
    rounded_verdict = {}
    for k, v in verdict.items():
        if isinstance(v, float):
            rounded_verdict[k] = _round_4dp(v)
        else:
            rounded_verdict[k] = v

    return {
        'generated_for': 'v0.4.0',
        'weights': weights,
        'theta': theta,
        'records': rounded_records,
        'retries': retries,
        'normalizations': normalizations,
        'aggregates': rounded_aggregates,
        'verdict': rounded_verdict,
    }


def write_json_output(output: Dict[str, Any], json_path: str):
    """
    Write JSON output with canonical format: sorted keys, indent 2, LF, trailing newline.
    """
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(output, f, sort_keys=True, indent=2, ensure_ascii=False)
        f.write('\n')


def generate_markdown_report(output: Dict[str, Any]) -> str:
    """
    Generate markdown report from JSON output.
    """
    lines = []

    # Preamble
    lines.append('# Comparison Report\n')
    lines.append("**Generated for**: v0.4.0\n")
    lines.append(f"**Weights**: retention {output['weights']['retention']}, robustness {output['weights']['robustness']}, brevity {output['weights']['brevity']}\n")
    lines.append(f"**Theta**: {output['theta']}\n")
    lines.append("**Scorer version**: 1.0\n")
    lines.append('\n## Limitations\n')
    lines.append('1. Single-model sampling: Outlines generated by single-shot prompts without ensemble variance characterization.\n')
    lines.append('2. KG conformance ≡ 1.0 by construction: Tautological — validator-gated rendering forces compliance; true divergence unmeasured.\n')
    lines.append('3. Generation asymmetry: Direct outline is one-shot verbatim; KG is validator-retry loop (per-source retry counts tabulated).\n')

    # Retry table
    retries = output['retries']
    if retries:
        lines.append('\n## Retry Counts (KG Extraction)\n')
        lines.append('| Entry ID | Retries |\n')
        lines.append('|---|---|\n')
        for entry_id in sorted(retries.keys()):
            count = retries[entry_id]
            if count is None:
                count_str = 'n/a'
            else:
                count_str = str(count)
            lines.append(f'| {entry_id} | {count_str} |\n')

    # Per-source table
    records = output['records']
    if records:
        lines.append('\n## Per-Source Scores\n')
        lines.append('| Source ID | Mode | Retention | Brevity | Robustness | Composite | Composite (excl. Conformance) | Precision |\n')
        lines.append('|---|---|---|---|---|---|---|---|\n')
        for record in records:
            source_id = record['source_id']
            mode = record['mode']

            def get_axis_val(axis_name):
                axis = record['axes'].get(axis_name, {})
                if axis.get('status') == 'SCORED':
                    val = axis.get('value')
                    if val is not None:
                        return f'{_round_4dp(val):.4f}'
                    else:
                        return '—'
                else:
                    return f"ABSTAINED({axis.get('reason', '?')})"

            ret = get_axis_val('retention')
            brev = get_axis_val('brevity')
            robust = get_axis_val('robustness')

            composite = record['composite']
            if composite.get('status') == 'SCORED':
                comp_val = f"{_round_4dp(composite['value']):.4f}"
            else:
                comp_val = f"ABSTAINED({composite.get('reason', '?')})"

            excl_val = record.get('composite_excl_conformance')
            if excl_val is not None:
                excl_str = f'{_round_4dp(excl_val):.4f}'
            else:
                excl_str = '—'

            precision = record['axes']['retention'].get('precision')
            if isinstance(precision, dict):
                precision_str = f"ABSTAINED({precision.get('reason', '?')})"
            elif precision is not None:
                precision_str = f'{_round_4dp(precision):.4f}'
            else:
                precision_str = '—'

            lines.append(f'| {source_id} | {mode} | {ret} | {brev} | {robust} | {comp_val} | {excl_str} | {precision_str} |\n')

    # Aggregates
    agg = output['aggregates']
    lines.append('\n## Aggregates (Paired Entries)\n')
    lines.append(f"**Paired N**: {agg.get('paired_n', 0)}\n")

    if agg.get('paired_n', 0) > 0:
        lines.append('\n### Per-Mode Statistics\n')
        lines.append('| Mode | Retention | Brevity | Robustness | Composite | Composite (excl. Conformance) |\n')
        lines.append('|---|---|---|---|---|---|\n')

        for mode in ['direct', 'kg']:
            mode_agg = agg.get(mode, {})  # build_json_output puts the modes at the top level
            ret_mean = mode_agg.get('retention', {}).get('mean')
            brev_mean = mode_agg.get('brevity', {}).get('mean')
            robust_mean = mode_agg.get('robustness', {}).get('mean')
            comp_mean = mode_agg.get('composite', {}).get('mean')
            excl_mean = mode_agg.get('composite_excl_conformance', {}).get('mean')

            ret_str = f'{_round_4dp(ret_mean):.4f}' if ret_mean is not None else '—'
            brev_str = f'{_round_4dp(brev_mean):.4f}' if brev_mean is not None else '—'
            robust_str = f'{_round_4dp(robust_mean):.4f}' if robust_mean is not None else '—'
            comp_str = f'{_round_4dp(comp_mean):.4f}' if comp_mean is not None else '—'
            excl_str = f'{_round_4dp(excl_mean):.4f}' if excl_mean is not None else '—'

            lines.append(f'| {mode} | {ret_str} | {brev_str} | {robust_str} | {comp_str} | {excl_str} |\n')

    # Per-axis winners
    verdict = output['verdict']
    lines.append('\n## Verdicts\n')
    lines.append('\n### Per-Axis Winner\n')
    for axis in ['retention', 'brevity', 'robustness']:
        winner = verdict.get(f'{axis}_winner')
        if winner:
            lines.append(f'- **{axis.capitalize()}**: {winner}\n')

    lines.append(f'\n### Overall Composite: {verdict.get("overall", "—")}\n')
    lines.append(f'### Overall Composite (excl. Conformance): {verdict.get("overall_excl_conformance", "—")}\n')

    # Recommendation
    lines.append(f'\n## Recommendation: {verdict.get("recommendation", "—")}\n')
    lines.append(f'{verdict.get("rationale", "")}\n')

    return ''.join(lines)


def rescore_verify(json_path: str, corpus_path: str, renderings_dir: str,
                   weights: Dict[str, float], theta: float) -> Tuple[int, str]:
    """
    Rescore and compare against committed JSON. Return (exit_code, message).
    """
    # Recompute
    records, retries, normalizations = process_corpus(corpus_path, renderings_dir, weights, theta)
    agg = compute_aggregates(records)
    verd = compute_verdict(agg)
    new_output = build_json_output(records, agg, verd, retries, normalizations, weights, theta)

    # Load committed JSON
    with open(json_path, 'r', encoding='utf-8') as f:
        committed_json_str = f.read()
    _committed_output = json.loads(committed_json_str)

    # Serialize new output to JSON string (canonical format)
    new_json_str = json.dumps(new_output, sort_keys=True, indent=2, ensure_ascii=False)
    new_json_str += '\n'

    if new_json_str == committed_json_str:
        return 0, 'RESCORE OK'
    else:
        # Generate diff summary
        committed_lines = committed_json_str.split('\n')
        new_lines = new_json_str.split('\n')

        diff_lines = []
        for i, (c_line, n_line) in enumerate(zip(committed_lines, new_lines)):
            if c_line != n_line:
                diff_lines.append(f'Line {i+1}:')
                diff_lines.append(f'  < {c_line[:80]}')
                diff_lines.append(f'  > {n_line[:80]}')
                if len(diff_lines) > 10:  # Limit to first few diffs
                    break

        diff_summary = '\n'.join(diff_lines)
        return 1, f'RESCORE MISMATCH:\n{diff_summary}'


def main():
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description='Score nested-notes corpus, aggregate, compute verdict.'
    )
    parser.add_argument('--corpus', type=str,
                       default='benchmarks/corpus/corpus.json',
                       help='Corpus JSON path (default benchmarks/corpus/corpus.json)')
    parser.add_argument('--renderings', type=str,
                       default='benchmarks/renderings',
                       help='Renderings directory (default benchmarks/renderings)')
    parser.add_argument('--out-json', type=str,
                       default='benchmarks/reports/comparison-v0.4.0.json',
                       help='Output JSON path')
    parser.add_argument('--out-md', type=str,
                       default='benchmarks/reports/comparison-v0.4.0.md',
                       help='Output Markdown path')
    parser.add_argument('--weights', type=str, default=None,
                       help='Weights as retention,robustness,brevity (default 0.5,0.3,0.2)')
    parser.add_argument('--theta', type=float, default=0.5,
                       help='Coverage threshold (default 0.5)')
    parser.add_argument('--rescore', action='store_true',
                       help='Verify recomputed vs committed JSON')

    args = parser.parse_args()

    # Parse weights
    weights = {'retention': 0.5, 'robustness': 0.3, 'brevity': 0.2}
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

    # Rescore mode
    if args.rescore:
        exit_code, message = rescore_verify(args.out_json, args.corpus, args.renderings,
                                             weights, args.theta)
        print(message)
        sys.exit(exit_code)

    # Normal mode: process corpus
    records, retries, normalizations = process_corpus(args.corpus, args.renderings,
                                                       weights, args.theta)
    agg = compute_aggregates(records)
    verd = compute_verdict(agg)
    output = build_json_output(records, agg, verd, retries, normalizations, weights, args.theta)

    # Write JSON
    Path(args.out_json).parent.mkdir(parents=True, exist_ok=True)
    write_json_output(output, args.out_json)

    # Write Markdown
    Path(args.out_md).parent.mkdir(parents=True, exist_ok=True)
    md_report = generate_markdown_report(output)
    with open(args.out_md, 'w', encoding='utf-8') as f:
        f.write(md_report)

    sys.exit(0)


if __name__ == '__main__':
    main()
