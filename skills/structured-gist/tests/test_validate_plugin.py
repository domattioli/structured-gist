"""validate_plugin.sh, run against a stand-in for the claude CLI."""
import os
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "validate_plugin.sh"

ADVICE = """\
\u203c Found 1 plugin directory warning:
  > .claude-plugin/plugin.json icon: No icon (ICON_MISSING).
These plugin directory checks do not change the result below.
\u221a Validation passed
"""
WARNING = """\
\u203c Found 1 warning:
  > version: No version specified.
\u221a Validation passed with warnings
"""


@pytest.mark.parametrize("cli_output,exit_code", [(ADVICE, 0), (WARNING, 1)], ids=["advice", "warning"])
def test_dereferenced_copy_verdict(tmp_path, cli_output, exit_code):
    """
    Directory advice does not change the CLI's verdict, but any line with the
    word "warning" failed the script. A real warning must still fail it.
    """
    (tmp_path / "out.txt").write_text(cli_output, encoding="utf-8")
    cli = tmp_path / "claude"
    cli.write_text(f'#!/bin/sh\ncat "{tmp_path}/out.txt"\n', encoding="utf-8")
    cli.chmod(0o755)
    result = subprocess.run(
        ["bash", str(SCRIPT)], capture_output=True, text=True,
        env={**os.environ, "PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}"},
    )
    assert result.returncode == exit_code, result.stdout + result.stderr
    assert ("validate_plugin: OK" in result.stdout) == (exit_code == 0)
