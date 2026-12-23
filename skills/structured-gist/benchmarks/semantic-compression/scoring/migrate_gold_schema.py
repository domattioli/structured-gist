#!/usr/bin/env python3
"""
Migration script to add epistemic category support and attaches_to field to gold.json files.

This script:
1. Scans each fact's source_quote for hedge/qualifier language
2. Marks facts with hedge language as "epistemic" category (weight 3)
3. Adds optional "attaches_to" field support (for referencing other facts)
4. Is idempotent (safe to run multiple times)
5. Logs changes and flags ambiguous cases

A file that already uses the new schema (any fact with category "epistemic",
an "attaches_to" target or an "epistemic_candidate" flag) is left byte for byte
as it is: its categories and weights were chosen by an author or an earlier
run, and recorded scores depend on them. The log names each skipped file, its
hedged facts that are not epistemic, and any epistemic weight other than 3.

A file that cannot be read or has the wrong shape is reported and left alone,
the other files are still migrated, and the exit code is 1.

Write format, fixed so that reruns can be compared byte for byte:
json.dumps(data, indent=2, sort_keys=False, ensure_ascii=True) followed by one
trailing newline. Only files that change are written.
"""

import json
import os
import re
import sys
from pathlib import Path
from typing import Dict, List, Set

# Hedge/qualifier language patterns. Kept apart from hedge_lexicon.json on
# purpose: a lexicon edit must not change the category or weight of gold facts.
HEDGE_PATTERNS = [
    r'\blikely\b',
    r'\bpossibly\b',
    r'\bunconfirmed\b',
    r'\bprobably\b',
    r'\bmay\b',
    r'\bmight\b',
    r'\bcould\b',
    r'\bappears\b',
    r'\bappears to\b',
    r'\bseems\b',
    r'\bseems to\b',
    r'\bsuggest\b',
    r'\bindicates\b',
    r'\bhints\b',
    r'\bsuspected\b',
    r'\bbelieved\b',
    r'\ballege\b',
    r'\bresembles\b',
    r'\blooks like\b',
    r'\bapparently\b',
    r'\bpresumably\b',
]

HEDGE_REGEX = re.compile('|'.join(HEDGE_PATTERNS), re.IGNORECASE)

# Categories that are generic enough to convert to epistemic. Every other
# category is too specific to overwrite, so its hedged facts are only flagged.
GENERIC_CATEGORIES = {'descriptive'}

EPISTEMIC_WEIGHT = 3


def contains_hedge(text: str) -> bool:
    """Check if text contains hedge/qualifier language."""
    return bool(HEDGE_REGEX.search(text))


def uses_new_schema(facts: List[Dict]) -> bool:
    """
    Check if any fact already carries a value this script or a new-schema author
    sets. A null attaches_to is no sign of that: it is legal on any fact.
    """
    return any(
        fact.get('category') == 'epistemic'
        or fact.get('attaches_to') is not None
        or 'epistemic_candidate' in fact
        for fact in facts
    )


def load_gold(file_path: str) -> Dict:
    """Read a gold.json file. Raises ValueError if its shape is wrong."""
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("top level is not an object")
    facts = data.get('facts', [])
    if not isinstance(facts, list):
        raise ValueError("'facts' is not a list")
    for index, fact in enumerate(facts):
        if not isinstance(fact, dict):
            raise ValueError(f"facts[{index}] is not an object")
        if not isinstance(fact.get('source_quote', ''), str):
            raise ValueError(f"facts[{index}]: 'source_quote' is not a string")
        for key in ('id', 'category', 'attaches_to'):
            if not isinstance(fact.get(key), (str, type(None))):
                raise ValueError(f"facts[{index}]: '{key}' is not a string")
    return data


def migrate_fact(fact: Dict, file_path: str, fact_id: str) -> tuple[bool, str]:
    """
    Migrate a single fact.
    Returns (changed, log_message)
    """
    changes = []
    source_quote = fact.get('source_quote', '')
    current_category = fact.get('category', '')

    # Check for hedge language in source_quote
    if contains_hedge(source_quote):
        # Already has epistemic? Skip.
        if current_category == 'epistemic':
            return False, None

        # If it's a generic category, convert to epistemic
        if current_category in GENERIC_CATEGORIES:
            fact['category'] = 'epistemic'
            fact['weight'] = EPISTEMIC_WEIGHT
            changes.append(f"converted '{current_category}' → 'epistemic'")

        # If no category, set to epistemic
        elif not current_category:
            fact['category'] = 'epistemic'
            fact['weight'] = EPISTEMIC_WEIGHT
            changes.append("set category to 'epistemic' (was empty)")

        # If it's a specific category, flag as candidate
        elif 'epistemic_candidate' not in fact:
            fact['epistemic_candidate'] = True
            changes.append(f"flagged as epistemic_candidate (current: '{current_category}')")

    # Ensure attaches_to field is schema-legal (optional, may not be populated)
    # This is a no-op for migration, but documents that the field is supported
    if 'attaches_to' not in fact and contains_hedge(source_quote):
        # We could demonstrate setting attaches_to for obvious dependencies,
        # but the task says "should NOT need to populate this for every fact"
        # so we'll just ensure the field CAN be present
        pass

    if changes:
        log_msg = f"{file_path} :: {fact_id}: {', '.join(changes)}"
        return True, log_msg
    return False, None


def migrate_gold_json(file_path: str) -> tuple[bool, List[str]]:
    """
    Migrate a single gold.json file.
    Returns (changed, list of log messages)
    """
    data = load_gold(file_path)

    # Every file is called gold.json, so name the case too.
    log_name = f"{Path(file_path).parent.name}/{Path(file_path).name}"
    logs = []
    changed = False

    # Migrate facts
    if 'facts' in data and uses_new_schema(data['facts']):
        unmarked = [
            f"{fact.get('id')} (candidate)" if 'epistemic_candidate' in fact else str(fact.get('id'))
            for fact in data['facts']
            if fact.get('category') != 'epistemic' and contains_hedge(fact.get('source_quote', ''))
        ]
        logs.append(
            f"{log_name}: SKIPPED, already uses the new schema. "
            f"Hedged facts not marked epistemic: {', '.join(unmarked) or 'none'}"
        )
    elif 'facts' in data:
        for fact in data['facts']:
            fact_id = fact.get('id', 'unknown')
            fact_changed, log_msg = migrate_fact(fact, log_name, fact_id)
            if fact_changed:
                changed = True
                if log_msg:
                    logs.append(log_msg)

    # Validate attaches_to references (optional check during migration)
    if 'facts' in data:
        fact_ids: Set[str] = {fact.get('id') for fact in data['facts'] if fact.get('id')}
        for fact in data['facts']:
            # null means "qualifies no other fact", same as leaving the key out
            if fact.get('attaches_to') is not None:
                target_id = fact.get('attaches_to')
                if target_id not in fact_ids:
                    logs.append(
                        f"{log_name} :: {fact.get('id')}: "
                        f"WARNING: attaches_to '{target_id}' does not exist"
                    )

            if fact.get('category') == 'epistemic' and fact.get('weight') != EPISTEMIC_WEIGHT:
                logs.append(
                    f"{log_name} :: {fact.get('id')}: NOTE: epistemic weight is "
                    f"{fact.get('weight')}, not {EPISTEMIC_WEIGHT} (left as it is)"
                )

    # Write back only if changed
    if changed:
        text = json.dumps(data, indent=2, sort_keys=False, ensure_ascii=True) + '\n'
        with open(file_path, 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)
        logs.insert(0, f"✓ {log_name}")

    return changed, logs


def main():
    """
    Migrate all gold.json files under regression/ and pressure-tests/.
    Returns the exit code: 1 if any file could not be migrated, else 0.
    """
    repo_root = Path(__file__).parent.parent  # benchmarks/semantic-compression/

    target_dirs = [
        repo_root / 'regression',
        repo_root / 'pressure-tests',
    ]

    all_logs = []
    file_count = 0
    changed_count = 0
    failed_count = 0

    for target_dir in target_dirs:
        if not target_dir.exists():
            print(f"Skipping non-existent directory: {target_dir}")
            continue

        # Find all gold.json files
        for gold_file in sorted(target_dir.glob('*/gold.json')):
            file_count += 1
            try:
                changed, logs = migrate_gold_json(str(gold_file))
            except (OSError, ValueError) as e:
                failed_count += 1
                all_logs.append(f"✗ {gold_file.parent.name}/{gold_file.name}: ERROR: {e}")
                continue
            if changed:
                changed_count += 1
            all_logs.extend(logs)

    # Print summary
    print(f"\n{'='*70}")
    print(f"Migration Summary: {changed_count}/{file_count} files changed")
    print(f"{'='*70}\n")

    for log in all_logs:
        print(log)

    if failed_count > 0:
        print(f"\n✗ {failed_count} file(s) could not be migrated, {changed_count} updated.")
    elif changed_count > 0:
        print(f"\n{'='*70}")
        print(f"✓ Migration complete. {changed_count} file(s) updated.")
        print(f"{'='*70}")
    elif all_logs:
        print("\nNo file changed. Read the lines above.")
    else:
        print("\nNo changes needed.")
    return 1 if failed_count else 0


if __name__ == '__main__':
    sys.exit(main())
