"""CLI tests for claim_list: --help, --version and a stdin round trip."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

RENDER = Path(__file__).resolve().parent.parent / "render"
TESTS = Path(__file__).resolve().parent
SKILL = TESTS.parent / "SKILL.md"


def _skill_version():
    m = re.search(r'^version:\s*"?([0-9][^"\s]*)"?\s*$', SKILL.read_text(encoding="utf-8"), re.M)
    assert m, "SKILL.md has no version"
    return m.group(1)


def _run(args, stdin="", **extra_env):
    env = dict(os.environ, **extra_env)
    env["PYTHONPATH"] = os.pathsep.join(
        [str(RENDER), str(TESTS), env.get("PYTHONPATH", "")]
    )
    return subprocess.run(
        [sys.executable, "-m", "claim_list", *args],
        input=stdin, capture_output=True, text=True, encoding="utf-8", env=env,
    )


def test_help_exits_zero():
    result = _run(["--help"])
    assert result.returncode == 0, result.stderr
    assert "usage:" in result.stdout


def test_version_exits_zero():
    result = _run(["--version"])
    assert result.returncode == 0, result.stderr
    assert _skill_version() in result.stdout


def test_unreadable_file_is_a_one_line_error(tmp_path):
    """A missing file, a directory and a non-UTF-8 file each ended in a traceback."""
    not_utf8 = tmp_path / "latin1.md"
    not_utf8.write_bytes(b"- Caf\xe9\n")
    for path in (tmp_path / "missing.md", tmp_path, not_utf8):
        result = _run([str(path)])
        assert result.returncode == 1
        assert result.stdout == ""
        assert result.stderr.startswith("Error: "), result.stderr
        assert len(result.stderr.splitlines()) == 1, result.stderr


def test_stdin_is_read_as_utf8_in_any_locale():
    """With a cp1252 stdin the markers did not parse: no records, exit 0."""
    outline = "```text\n- Concept\n    ↪ One full explanation sentence here.\n```\n"
    result = _run([], stdin=outline, PYTHONIOENCODING="cp1252")
    assert result.returncode == 0, result.stderr
    assert len(result.stdout.splitlines()) == 1, result.stdout


def test_stdin_round_trip_one_record():
    outline = "```text\n- Concept\n    ↪ One full explanation sentence here.\n```\n"
    result = _run([], stdin=outline)
    assert result.returncode == 0, result.stderr
    lines = [l for l in result.stdout.splitlines() if l.strip()]
    assert len(lines) == 1, result.stdout
    json.loads(lines[0])


def test_cli_reports_modality_and_polarity():
    """Every record used to say assertion/affirmative, whatever the claim said."""
    outline = (
        "```text\n- Release\n    ↪ Registrar is likely Squarespace.\n"
        "    ↪ Deploys must not run on Friday.\n    ↪ The cron ran.\n```\n"
    )
    result = _run([], stdin=outline)
    assert result.returncode == 0, result.stderr
    got = [(r["modality"], r["polarity"]) for r in map(json.loads, result.stdout.splitlines())]
    assert got == [
        ("epistemic_hedge", "affirmative"),
        ("deontic_hedge", "negative"),
        ("assertion", "affirmative"),
    ]
