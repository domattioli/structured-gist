#!/usr/bin/env python3
"""
Cost-telemetry aggregation for nested-notes direct vs KG mode comparison.

Pure stdlib, deterministic except for render_ms (wall-clock). Token estimates
are bytes/4 heuristic, not actual LLM tokenization.

Metrics per source, per mode:
  - source_bytes, source_words
  - direct: artifact bytes/words from direct.md
  - kg: graph_bytes, graph_nodes, graph_edges from kg.json; artifact bytes/words
        from kg.md; retries from kg.meta.json
  - overhead_ratio = (kg.json_bytes + kg.md_bytes) / direct.md_bytes
  - est_tokens = bytes/4 (proxy; state in output headers)
  - render_ms = wall-clock time for kg_render.py per source, null when the render failed
"""

import argparse
import json
import os
import sys
import time
import subprocess
from typing import Dict, List, Any, Optional
from statistics import mean, median, stdev

# Determinism: bytes/4 as token proxy
TOKEN_PROXY_DIVISOR = 4


def _word_count(text: str) -> int:
    """Count words: split on whitespace."""
    return len(text.split())


def read_file_bytes(path: str) -> bytes:
    """Read file as bytes."""
    try:
        with open(path, 'rb') as f:
            return f.read()
    except Exception as e:
        raise IOError(f"Failed to read {path}: {e}")


def read_file_text(path: str) -> str:
    """Read file as text."""
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return f.read()
    except Exception as e:
        raise IOError(f"Failed to read {path}: {e}")


def load_json_file(path: str) -> Dict[str, Any]:
    """Load JSON file."""
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        raise IOError(f"Failed to load JSON {path}: {e}")


def time_render(kg_json_path: str, script_dir: str) -> Optional[float]:
    """
    Time kg_render.py execution in ms.
    Renders to /dev/null, returns elapsed time in ms, or None when the render failed.
    """
    kg_render_script = os.path.join(script_dir, '..', 'scripts', 'kg_render.py')
    try:
        start = time.monotonic()
        subprocess.run(
            ['python3', kg_render_script, kg_json_path, '--level', 'deep'],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=True,
            timeout=30
        )
        elapsed = time.monotonic() - start
        return elapsed * 1000  # Convert to ms
    except Exception:
        # Render failed or timeout: there is no time to report, and 0 would pull the mean down
        return None


def analyze_source(source_id: str, renderings_dir: str, script_dir: str) -> Dict[str, Any]:
    """
    Analyze one source: bytes, words, overhead, retries, render time.
    Returns dict with all metrics.
    """
    source_dir = os.path.join(renderings_dir, source_id)

    # Read files
    direct_path = os.path.join(source_dir, 'direct.md')
    kg_json_path = os.path.join(source_dir, 'kg.json')
    kg_md_path = os.path.join(source_dir, 'kg.md')
    kg_meta_path = os.path.join(source_dir, 'kg.meta.json')

    # Direct mode
    direct_bytes = len(read_file_bytes(direct_path))
    direct_text = read_file_text(direct_path)
    direct_words = _word_count(direct_text)

    # KG mode
    kg_json_bytes = len(read_file_bytes(kg_json_path))
    kg_json_data = load_json_file(kg_json_path)
    graph_nodes = len(kg_json_data.get('nodes', []))
    graph_edges = len(kg_json_data.get('edges', []))

    kg_md_bytes = len(read_file_bytes(kg_md_path))
    kg_md_text = read_file_text(kg_md_path)
    kg_md_words = _word_count(kg_md_text)

    kg_meta = load_json_file(kg_meta_path)
    retries = kg_meta.get('retries', 0)

    # Calculations
    kg_total_emitted = kg_json_bytes + kg_md_bytes
    overhead_ratio = kg_total_emitted / direct_bytes if direct_bytes > 0 else 0.0

    # Render timing
    render_ms = time_render(kg_json_path, script_dir)

    return {
        'source_id': source_id,
        'source_bytes': len(read_file_bytes(
            os.path.join(os.path.dirname(renderings_dir), 'corpus', 'sources', f'{source_id}.md')
        )),
        'source_words': _word_count(read_file_text(
            os.path.join(os.path.dirname(renderings_dir), 'corpus', 'sources', f'{source_id}.md')
        )),
        'direct_bytes': direct_bytes,
        'direct_words': direct_words,
        'direct_est_tokens': direct_bytes // TOKEN_PROXY_DIVISOR,
        'kg_json_bytes': kg_json_bytes,
        'kg_json_nodes': graph_nodes,
        'kg_json_edges': graph_edges,
        'kg_md_bytes': kg_md_bytes,
        'kg_md_words': kg_md_words,
        'kg_total_emitted_bytes': kg_total_emitted,
        'kg_est_tokens': kg_total_emitted // TOKEN_PROXY_DIVISOR,
        'overhead_ratio': overhead_ratio,
        'retries': retries,
        'render_ms': render_ms,
    }


def compute_aggregates(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Compute aggregates: means, medians, min/max, retry distribution."""
    if not records:
        return {}

    overhead_ratios = [r['overhead_ratio'] for r in records]
    render_times = [r['render_ms'] for r in records if r['render_ms'] is not None]
    retry_counts = [r['retries'] for r in records]

    # Retry distribution (string keys for JSON compatibility)
    retry_dist = {'0': 0, '1': 0, '2+': 0}
    for retries in retry_counts:
        if retries == 0:
            retry_dist['0'] += 1
        elif retries == 1:
            retry_dist['1'] += 1
        else:
            retry_dist['2+'] += 1

    return {
        'num_sources': len(records),
        'overhead_ratio_mean': mean(overhead_ratios),
        'overhead_ratio_median': median(overhead_ratios),
        'overhead_ratio_min': min(overhead_ratios),
        'overhead_ratio_max': max(overhead_ratios),
        'overhead_ratio_stdev': stdev(overhead_ratios) if len(overhead_ratios) > 1 else 0.0,
        'total_retries': sum(retry_counts),
        'retry_distribution': retry_dist,
        'render_failures': len(records) - len(render_times),
        'render_ms_mean': mean(render_times) if render_times else None,
        'render_ms_median': median(render_times) if render_times else None,
        'render_ms_min': min(render_times) if render_times else None,
        'render_ms_max': max(render_times) if render_times else None,
    }


def print_text_report(records: List[Dict[str, Any]], aggregates: Dict[str, Any]):
    """Print human-readable text table."""
    print("=" * 120)
    print("nested-notes Cost Report: Direct Mode vs KG Mode")
    print("=" * 120)
    print()
    print("NOTE: est_tokens = bytes/4 heuristic, NOT actual LLM tokenization")
    print("      render_ms = wall-clock time; only nondeterministic value")
    print()

    # Per-source table
    header = (
        f"{'source_id':<30} "
        f"{'direct_B':<10} "
        f"{'kg_total_B':<10} "
        f"{'overhead':<10} "
        f"{'retries':<8} "
        f"{'render_ms':<10}"
    )
    print(header)
    print("-" * len(header))

    for record in records:
        render = 'failed' if record['render_ms'] is None else f"{record['render_ms']:.1f}"
        print(
            f"{record['source_id']:<30} "
            f"{record['direct_bytes']:<10} "
            f"{record['kg_total_emitted_bytes']:<10} "
            f"{record['overhead_ratio']:<10.2f} "
            f"{record['retries']:<8} "
            f"{render:<10}"
        )

    print()
    print("=" * 120)
    print("Aggregates")
    print("=" * 120)
    print(f"Sources: {aggregates['num_sources']}")
    print()
    print("Overhead Ratio (KG / Direct):")
    print(f"  mean:   {aggregates['overhead_ratio_mean']:.3f}")
    print(f"  median: {aggregates['overhead_ratio_median']:.3f}")
    print(f"  min:    {aggregates['overhead_ratio_min']:.3f}")
    print(f"  max:    {aggregates['overhead_ratio_max']:.3f}")
    print(f"  stdev:  {aggregates['overhead_ratio_stdev']:.3f}")
    print()
    print("Retries:")
    print(f"  total: {aggregates['total_retries']}")
    print(f"  distribution: {aggregates['retry_distribution']['0']} sources @0, "
          f"{aggregates['retry_distribution']['1']} @1, {aggregates['retry_distribution']['2+']} @2+")
    print()
    print("Render Time (kg_render.py):")
    if aggregates['render_ms_mean'] is not None:
        print(f"  mean:   {aggregates['render_ms_mean']:.1f} ms")
        print(f"  median: {aggregates['render_ms_median']:.1f} ms")
        print(f"  min:    {aggregates['render_ms_min']:.1f} ms")
        print(f"  max:    {aggregates['render_ms_max']:.1f} ms")
    print(f"  failed: {aggregates['render_failures']} of {aggregates['num_sources']} sources (not in the times above)")
    print()


def main():
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description='Cost-telemetry aggregation for nested-notes mode comparison.'
    )
    parser.add_argument(
        '--renderings',
        type=str,
        default=None,
        help='Renderings directory (default: ./renderings relative to script)'
    )
    parser.add_argument(
        '--json',
        action='store_true',
        help='Output JSON instead of human-readable table'
    )
    args = parser.parse_args()

    # Resolve renderings dir
    script_dir = os.path.dirname(os.path.abspath(__file__))
    if args.renderings:
        renderings_dir = os.path.abspath(args.renderings)  # also drops a trailing slash
    else:
        renderings_dir = os.path.join(script_dir, 'renderings')

    if not os.path.isdir(renderings_dir):
        sys.stderr.write(f"Error: renderings directory not found: {renderings_dir}\n")
        sys.exit(2)

    # Load corpus
    corpus_path = os.path.join(script_dir, 'corpus', 'corpus.json')
    try:
        corpus = load_json_file(corpus_path)
    except Exception as e:
        sys.stderr.write(f"Error: failed to load corpus: {e}\n")
        sys.exit(2)

    # Analyze each source (sorted by id for determinism)
    source_ids = sorted([s['id'] for s in corpus])
    records = []
    for source_id in source_ids:
        try:
            record = analyze_source(source_id, renderings_dir, script_dir)
            records.append(record)
        except Exception as e:
            sys.stderr.write(f"Error analyzing {source_id}: {e}\n")
            sys.exit(2)

    # Compute aggregates
    aggregates = compute_aggregates(records)

    # Output
    if args.json:
        output = {
            'records': records,
            'aggregates': aggregates
        }
        json.dump(output, sys.stdout, indent=2, sort_keys=True)
        sys.stdout.write('\n')
    else:
        print_text_report(records, aggregates)


if __name__ == '__main__':
    main()
