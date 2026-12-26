#!/usr/bin/env python3
"""
Semantic-compression eval suite runner.

Reads suite.json, iterates cases, supports --lane argument (deterministic or judged).

DETERMINISTIC lane:
  - Loads source.md + gold.json for each case
  - Runs deterministic scoring (structure, compression ratio, conformance)
  - Writes to results/deterministic.json
  - 100% reproducible (no model calls, no timestamps embedded in scores)

JUDGED lane:
  - Computes cache key from case inputs
  - Checks .cache/judged/<sha256>.json for cached result
  - If cached: reads it (cache hit)
  - If not cached and no model access: outputs "unavailable" marker
  - Never fabricates results or falls back to deterministic output
  - Exits 2 when any result is unavailable

Both lanes check suite.json and every case in the lane first. A broken suite, a
missing case or a missing input file stops the run with exit 1, and the results
file stays as it was. A case without renderings/ only prints a warning.
"""
import argparse
import hashlib
import json
import sys
import tempfile
from pathlib import Path

# Import the deterministic scoring module
from scoring import deterministic as det_module
from cache_key import compute_cache_key

HERE = Path(__file__).resolve().parent
ROOT = HERE  # Test cases are in HERE/regression and HERE/pressure-tests
RESULTS = HERE / "results"
TEST_CLASSES = ["regression", "pressure-tests"]
LEVELS = ["skim", "standard", "deep"]
LANES = ("deterministic", "judged")
CACHE_DIR = HERE / ".cache" / "judged"


# Hand-written notes for the README example. Each one describes one rendering, so
# a case without an entry gets no "Key structure" section.
README_KEY_STRUCTURE = {
    "registrar-hedge": """
**Key structure:**
- The registrar hedge is the concept node `Registrar unconfirmed`, so the uncertainty is stated on the node itself
- Its `▸ Candidates` attribute lists three enumerated children (a./b./c.), each keeping its own qualifier: Squarespace Domains as likely, Google Domains legacy as possibly, and another registrar
- The `▸ First step` explanation keeps how to identify the registrar: from whois and the Squarespace/Domains dashboard, with the user
""",
}


def read(path: Path) -> str:
    """Read file contents."""
    return path.read_text(encoding="utf-8")


def load_json(p: Path) -> dict:
    """Load JSON file."""
    return json.loads(p.read_text(encoding="utf-8"))


def compute_suite_sha256() -> str:
    """Compute SHA-256 of suite.json file content."""
    suite_path = HERE / "suite.json"
    content = suite_path.read_bytes()
    return hashlib.sha256(content).hexdigest()


def fail(problems: list) -> None:
    """Print every problem and stop the run before any results file is written."""
    for problem in problems:
        print(f"ERROR: {problem}", file=sys.stderr)
    sys.exit(1)


def lane_cases(lane: str, required_files: tuple) -> list:
    """
    Validate suite.json and return (case_id, test_class, case_dir) for one lane.
    Any problem is an error: a skipped case would shrink the results in silence.
    """
    suite = load_json(HERE / "suite.json")
    cases = suite.get("cases") if isinstance(suite, dict) else None
    if not isinstance(cases, list) or not cases:
        fail(["suite.json has no cases"])

    found, problems, seen = [], [], set()
    for i, case in enumerate(cases):
        case_id = case.get("id") if isinstance(case, dict) else None
        if not case_id:
            problems.append(f"suite.json case {i} has no id")
            continue
        if case_id in seen:
            problems.append(f"suite.json lists {case_id} twice")
            continue
        seen.add(case_id)
        if case.get("lane") not in LANES:
            problems.append(f"{case_id} has unknown lane {case.get('lane')!r}")
            continue
        if case["lane"] != lane:
            continue

        test_class = next((c for c in TEST_CLASSES if (ROOT / c / case_id).is_dir()), None)
        if test_class is None:
            problems.append(f"case {case_id} not found in regression/ or pressure-tests/")
            continue
        case_dir = ROOT / test_class / case_id
        problems += [f"{case_id} missing {name}" for name in required_files
                     if not (case_dir / name).is_file()]
        found.append((case_id, test_class, case_dir))

    if problems:
        fail(problems)
    return found


def run_deterministic_lane() -> dict:
    """
    Run deterministic scoring lane: no model calls, 100% reproducible.
    Returns results dict suitable for JSON serialization.
    """
    results = {}

    for case_id, test_class, case_dir in lane_cases("deterministic", ("source.md",)):
        source_text = read(case_dir / "source.md")
        rendering_root = case_dir / "renderings"
        if not rendering_root.exists():
            print(f"WARNING: {case_id} missing renderings/", file=sys.stderr)
            continue

        results[case_id] = {"test_class": test_class}
        for tier_dir in sorted(rendering_root.iterdir()):
            if not tier_dir.is_dir():
                continue
            tier = tier_dir.name
            results[case_id][tier] = {}
            for level in LEVELS:
                results[case_id][tier][level] = det_module.score_case_tier_level(
                    tier_dir / f"{level}.md", source_text
                )

    if not results:
        fail(["no deterministic case has renderings/; nothing to score"])

    # Write with sort_keys for reproducibility
    RESULTS.mkdir(exist_ok=True)
    out_path = RESULTS / "deterministic.json"
    out_path.write_text(
        json.dumps(results, indent=2, sort_keys=True),
        encoding="utf-8"
    )
    print(f"Wrote {out_path}")

    n_cases = len(results)
    n_scored = sum(
        1
        for tiers in results.values()
        for tier, levels in tiers.items()
        if tier != "test_class"
        for r in levels.values()
        if r.get("status") == "scored"
    )
    print(f"{n_cases} cases, {n_scored} (case,tier,level) renderings scored")

    return results


def run_judged_lane() -> dict:
    """
    Run judged scoring lane: requires model access or cached results.
    Returns results dict with "unavailable" markers for uncached cases.
    """
    results = {}

    CACHE_DIR.mkdir(parents=True, exist_ok=True)

    for case_id, test_class, case_dir in lane_cases("judged", ("source.md", "gold.json")):
        gold_content = read(case_dir / "gold.json")
        rendering_root = case_dir / "renderings"
        if not rendering_root.exists():
            print(f"WARNING: {case_id} missing renderings/", file=sys.stderr)
            continue

        results[case_id] = {"test_class": test_class}

        # For each tier/level, compute cache key and check cache
        for tier_dir in sorted(rendering_root.iterdir()):
            if not tier_dir.is_dir():
                continue
            tier = tier_dir.name
            results[case_id][tier] = {}

            for level in LEVELS:
                level_path = tier_dir / f"{level}.md"
                if not level_path.exists():
                    continue

                rendering_content = read(level_path)

                # For judged lane, we need prompt_content, but it's not stored per-rendering.
                # Use a placeholder for now.
                prompt_content = f"Judge semantic preservation for {case_id}/{tier}/{level}"
                # Model ID is unknown in this environment
                model_id = "none (judged cache only)"

                cache_key = compute_cache_key(
                    case_id, level, rendering_content, gold_content, prompt_content, model_id
                )
                cache_path = CACHE_DIR / f"{cache_key}.json"

                if cache_path.exists():
                    print(f"cache hit: {case_id}/{tier}/{level} -> {cache_key}")
                    cached_data = load_json(cache_path)
                    results[case_id][tier][level] = cached_data
                else:
                    print(f"cache miss: {case_id}/{tier}/{level} -> {cache_key} (unavailable)")
                    results[case_id][tier][level] = {
                        "status": "unavailable",
                        "message": "No cached judged result and no model access in this environment",
                        "cache_key": cache_key,
                    }

    # Write judged results
    RESULTS.mkdir(exist_ok=True)
    out_path = RESULTS / "judged.json"
    out_path.write_text(
        json.dumps(results, indent=2, sort_keys=True),
        encoding="utf-8"
    )
    print(f"Wrote {out_path}")

    n_cases = len(results)
    n_unavailable = sum(
        1
        for tiers in results.values()
        for tier, levels in tiers.items()
        if tier != "test_class"
        for r in levels.values()
        if r.get("status") == "unavailable"
    )
    print(f"{n_cases} cases, {n_unavailable} (case,tier,level) results unavailable (no cache, no model access)")

    return results


def has_unavailable(results: dict) -> bool:
    """True when any (case, tier, level) of a judged run has no cached result."""
    return any(
        r.get("status") == "unavailable"
        for tiers in results.values()
        for tier, levels in tiers.items()
        if tier != "test_class"
        for r in levels.values()
    )


def update_provenance(lane: str) -> None:
    """Update provenance.json with run metadata."""
    prov_path = HERE / "provenance.json"
    prov = load_json(prov_path)

    # Update with current run info
    prov["suite_sha256"] = compute_suite_sha256()

    if lane == "deterministic":
        prov["model_id"] = "none (deterministic lane)"
        prov["prompt_sha256"] = None
    elif lane == "judged":
        prov["model_id"] = "unknown (judged cache lookup)"
        prov["prompt_sha256"] = None

    prov_path.write_text(
        json.dumps(prov, indent=2, sort_keys=True),
        encoding="utf-8"
    )
    print(f"Updated {prov_path}")


def emit_readme_example(case_id: str, out_dir: Path) -> None:
    """
    Emit a before/after example for README.md.
    Reads source.md and opus-v0.5.0b1/standard rendering, writes to out_dir/readme_example.md.
    """
    # Find the case in regression or pressure-tests
    case_dir = None
    for test_class in TEST_CLASSES:
        candidate = ROOT / test_class / case_id
        if candidate.is_dir():
            case_dir = candidate
            break

    if not case_dir:
        print(f"ERROR: case {case_id} not found in regression/ or pressure-tests/", file=sys.stderr)
        sys.exit(1)

    source_path = case_dir / "source.md"
    rendering_path = case_dir / "renderings" / "opus-v0.5.0b1" / "standard.md"

    if not source_path.exists():
        print(f"ERROR: {case_id} missing source.md", file=sys.stderr)
        sys.exit(1)

    if not rendering_path.exists():
        print(f"ERROR: {case_id} missing renderings/opus-v0.5.0b1/standard.md", file=sys.stderr)
        sys.exit(1)

    source_text = read(source_path)
    rendering_text = read(rendering_path)

    source_words = len(source_text.split())
    rendering_words = len(rendering_text.split())
    compression = f"{100 * (1 - rendering_words / source_words):.1f}%" if source_words else "n/a (empty source)"
    key_structure = README_KEY_STRUCTURE.get(case_id, "")

    # Generate markdown block
    markdown = f"""### {case_id} (Before / After)

#### Before (source)

```
{source_text}
```

#### After (structured-gist rendering)

```text
{rendering_text}
```

**Metrics:**
- Source: {source_words} words
- Rendering: {rendering_words} words
- Compression: {compression}
{key_structure}"""

    # Write to out_dir/readme_example.md (tracked results/ is never touched here)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "readme_example.md"
    out_path.write_text(markdown, encoding="utf-8")
    print(f"Wrote {out_path}")


def main():
    parser = argparse.ArgumentParser(
        description="Run semantic-compression eval suite (deterministic or judged lane)"
    )
    parser.add_argument(
        "--lane",
        choices=["deterministic", "judged"],
        required=False,
        help="Scoring lane to run",
    )
    parser.add_argument(
        "--emit-readme-example",
        type=str,
        metavar="CASE_ID",
        help="Emit a before/after example for README.md",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=None,
        help="Directory for generated readme_example.md (default: a temporary directory)",
    )
    parser.add_argument(
        "--update",
        action="store_true",
        help="Rewrite the tracked provenance.json (lane runs only)",
    )
    args = parser.parse_args()

    if args.emit_readme_example:
        out_dir = args.out_dir or Path(tempfile.mkdtemp(prefix="readme_example_"))
        emit_readme_example(args.emit_readme_example, out_dir)
    elif args.lane:
        unavailable = False
        if args.lane == "deterministic":
            run_deterministic_lane()
        elif args.lane == "judged":
            unavailable = has_unavailable(run_judged_lane())
        if args.update:
            update_provenance(args.lane)
        if unavailable:
            sys.exit(2)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
