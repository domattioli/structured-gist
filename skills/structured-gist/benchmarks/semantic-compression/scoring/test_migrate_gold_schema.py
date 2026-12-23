#!/usr/bin/env python3
"""
Deterministic pytest tests for scoring/migrate_gold_schema.py. Every test runs
on a temp copy; the repository's gold.json files are only read.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SCORING = Path(__file__).resolve().parent
SUITE = SCORING.parent
SUITE_GOLD = sorted(SUITE.glob("regression/*/gold.json")) + sorted(
    SUITE.glob("pressure-tests/*/gold.json"))

sys.path.insert(0, str(SCORING))
from migrate_gold_schema import migrate_gold_json  # noqa: E402


def _fact(fid, category, quote, **extra):
    fact = {"id": fid, "text": quote, "category": category, "weight": 1.5,
            "source_quote": quote}
    fact.update(extra)
    return fact


OLD_SCHEMA = [
    _fact("f1", "descriptive", "The host is probably caf\u00e9-01 \u2192 edge"),
    _fact("f2", "outcome", "Latency could drop"),
    _fact("f3", "descriptive", "The host runs Linux"),
]


@pytest.fixture
def write_gold(tmp_path):
    def write(facts, name="case-a"):
        path = tmp_path / name / "gold.json"
        path.parent.mkdir()
        # Compact, unescaped and without a final newline: nothing here already
        # has the format the script must produce.
        path.write_text(json.dumps({"case_id": name, "facts": facts}, ensure_ascii=False),
                        encoding="utf-8")
        return path
    return write


def test_old_schema_case_is_migrated(write_gold):
    path = write_gold(OLD_SCHEMA)
    changed, _ = migrate_gold_json(str(path))
    facts = {f["id"]: f for f in json.loads(path.read_text(encoding="utf-8"))["facts"]}
    assert changed
    assert (facts["f1"]["category"], facts["f1"]["weight"]) == ("epistemic", 3)
    assert (facts["f2"]["category"], facts["f2"]["weight"]) == ("outcome", 1.5)
    assert facts["f2"]["epistemic_candidate"] is True
    assert facts["f3"] == OLD_SCHEMA[2]


def test_write_format_is_the_documented_one(write_gold):
    path = write_gold(OLD_SCHEMA)
    migrate_gold_json(str(path))
    raw = path.read_bytes()
    data = json.loads(raw)
    expected = json.dumps(data, indent=2, sort_keys=False, ensure_ascii=True) + "\n"
    assert raw == expected.encode("ascii")
    assert list(data) == ["case_id", "facts"]


def test_second_run_is_byte_identical(write_gold):
    path = write_gold(OLD_SCHEMA)
    assert migrate_gold_json(str(path))[0]
    first = path.read_bytes()
    assert migrate_gold_json(str(path)) == (False, [])
    assert path.read_bytes() == first


@pytest.mark.parametrize("authored", [
    _fact("f9", "epistemic", "possibly", weight=2),
    _fact("f9", "outcome", "The host runs Linux", attaches_to=None),
    _fact("f9", "outcome", "Latency could drop", epistemic_candidate=True),
], ids=["epistemic", "attaches_to", "candidate"])
def test_case_on_the_new_schema_is_left_alone(write_gold, authored):
    path = write_gold(OLD_SCHEMA + [authored])
    before = path.read_bytes()
    assert migrate_gold_json(str(path)) == (False, [])
    assert path.read_bytes() == before


def test_null_attaches_to_is_not_a_missing_target(write_gold):
    path = write_gold([
        _fact("f1", "outcome", "The host runs Linux", attaches_to=None),
        _fact("f2", "epistemic", "possibly", attaches_to="f7"),
    ])
    _, logs = migrate_gold_json(str(path))
    assert logs == ["case-a/gold.json :: f2: WARNING: attaches_to 'f7' does not exist"]


def test_hedge_in_any_other_category_is_flagged(write_gold):
    """The suite also uses "constraint" and "next_action"."""
    path = write_gold([_fact("f1", "constraint", "Writes may stall"),
                       _fact("f2", "next_action", "We might retry")])
    changed, _ = migrate_gold_json(str(path))
    facts = json.loads(path.read_text(encoding="utf-8"))["facts"]
    assert changed
    assert [f.get("epistemic_candidate") for f in facts] == [True, True]
    assert [f["weight"] for f in facts] == [1.5, 1.5]


def test_log_names_the_case(write_gold):
    for name in ("case-a", "case-b"):
        _, logs = migrate_gold_json(str(write_gold(OLD_SCHEMA, name)))
        assert len(logs) == 3
        assert all(f"{name}/gold.json" in line for line in logs)


def test_script_leaves_every_suite_case_unchanged(tmp_path):
    """Recorded scores were computed from these files, weights included."""
    assert len(SUITE_GOLD) == 10
    script = tmp_path / "scoring" / "migrate_gold_schema.py"
    script.parent.mkdir()
    shutil.copy(SCORING / script.name, script)
    copies = {}
    for gold in SUITE_GOLD:
        copy = tmp_path / gold.relative_to(SUITE)
        copy.parent.mkdir(parents=True)
        shutil.copy(gold, copy)
        copies[gold] = copy
    result = subprocess.run([sys.executable, str(script)], capture_output=True,
                            encoding="utf-8", env={"PYTHONIOENCODING": "utf-8"})
    assert result.returncode == 0, result.stderr
    assert "0/10 files changed" in result.stdout
    for gold, copy in copies.items():
        assert copy.read_bytes() == gold.read_bytes(), gold.parent.name
