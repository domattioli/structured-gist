#!/usr/bin/env python3
"""
Comprehensive pytest tests for nested-notes KG (knowledge graph) validation and rendering.
Tests spec 023 contracts: cli-contracts.md §4 (test_kg contract) + kg-schema.md.

Determinism: identical inputs → byte-identical output (SC-004).
Validation: every ERR_* has a rejecting fixture; INTERNAL_LINT_FAILURE has NO fixture (bug sentinel).
Self-lint: every rendered output passes lint_outline with zero violations (SC-003).
Granularity: skim ≤ standard ≤ deep word counts (FR-013).
Worked example: canonical.json renders byte-equal to SKILL.md ## Worked example.
Reference fences: every ```text fence in kg-mode.md lints clean.
"""

import json
import pytest
import subprocess
import sys
import re
import os
from pathlib import Path
from typing import List

# Import the linter and kg modules
sys.path.insert(0, str(Path(__file__).parent))
from lint_outline import lint_text

# Add scripts dir to path for kg imports
scripts_dir = Path(__file__).parent.parent / 'scripts'
sys.path.insert(0, str(scripts_dir))


# ============================================================================
# Test data fixtures
# ============================================================================

@pytest.fixture
def fixtures_dir():
    """Get the fixtures/kg directory."""
    return Path(__file__).parent / 'fixtures' / 'kg'


@pytest.fixture
def golden_dir(fixtures_dir):
    """Get the golden outputs directory."""
    return fixtures_dir / 'golden'


@pytest.fixture
def skill_md_path():
    """Get the SKILL.md file."""
    return Path(__file__).parent.parent / 'SKILL.md'


@pytest.fixture
def reference_kg_mode_path():
    """Get the reference/kg-mode.md file."""
    return Path(__file__).parent.parent / 'reference' / 'kg-mode.md'


def _get_valid_fixtures(fixtures_dir: Path) -> List[Path]:
    """Return list of all valid_*.json and canonical.json fixture files."""
    fixtures = []
    for f in fixtures_dir.glob('valid_*.json'):
        fixtures.append(f)
    canonical = fixtures_dir / 'canonical.json'
    if canonical.exists():
        fixtures.append(canonical)
    return sorted(fixtures)


def _get_bad_fixtures(fixtures_dir: Path) -> List[Path]:
    """Return list of all bad_*.json fixture files."""
    return sorted(fixtures_dir.glob('bad_*.json'))


def _extract_error_from_filename(filename: str) -> str:
    """
    Extract expected error name from filename.
    bad_rank_duplicate.json -> ERR_RANK
    bad_empty_text.json -> ERR_EMPTY_TEXT
    """
    # Remove bad_ prefix and .json suffix
    name = filename[4:-5]  # Strip 'bad_' and '.json'
    # Handle special case: bad_rank_duplicate -> ERR_RANK
    if name == 'rank_duplicate':
        return 'ERR_RANK'
    # Convert snake_case to UPPER_CASE
    return 'ERR_' + name.upper()


# ============================================================================
# Test 1: All valid fixtures validate cleanly
# ============================================================================

class TestValidFixtures:
    """Test that all valid_*.json fixtures pass validation at all stages."""

    def test_all_valid_fixtures_validate(self, fixtures_dir):
        """
        test_all_valid_fixtures_validate: every valid_*.json + canonical.json
        must pass kg_render.py --validate-only with exit 0.
        """
        valid_fixtures = _get_valid_fixtures(fixtures_dir)
        assert valid_fixtures, "No valid fixtures found"

        for fixture_path in valid_fixtures:
            result = subprocess.run(
                ['python3', str(scripts_dir / 'kg_render.py'), str(fixture_path), '--validate-only'],
                capture_output=True,
                text=True
            )
            assert result.returncode == 0, (
                f"{fixture_path.name} failed validation:\n"
                f"stdout: {result.stdout}\nstderr: {result.stderr}"
            )


# ============================================================================
# Test 2: Every error has a rejecting fixture
# ============================================================================

class TestErrorFixtures:
    """Test that every defined error has a rejecting fixture."""

    def test_every_err_has_rejecting_fixture(self, fixtures_dir):
        """
        test_every_err_has_rejecting_fixture: for each bad_*.json fixture,
        it must exit 2 and stderr must contain exactly the expected error name
        (derived from the filename).

        Special case: INTERNAL_LINT_FAILURE is a bug sentinel with NO fixture.
        We verify the fixture set covers all other ERR_* names from kg-schema.md.
        """
        # All error names from kg-schema.md (excluding INTERNAL_LINT_FAILURE, which is unreachable)
        expected_errors = {
            'ERR_SCHEMA',
            'ERR_DUPLICATE_ID',
            'ERR_DANGLING_REF',
            'ERR_UNKNOWN_NODE_TYPE',
            'ERR_EMPTY_TEXT',
            'ERR_WORD_BUDGET',
            'ERR_TEXT_STRAY_MARKER',
            'ERR_TEXT_DELIMITER_TAIL',
            'ERR_RANK',
            'ERR_UNKNOWN_EDGE_TYPE',
            'ERR_ATTR_UNDER_ATTR',
            'ERR_CONCEPT_DEPTH',
            'ERR_EDGE_TYPE_MISMATCH',
            'ERR_MULTIPLE_PARENTS',
            'ERR_CYCLE',
            'ERR_NO_ROOT',
            'ERR_ORPHAN',
            'ERR_MIXED_PART_ORDER',
            'ERR_MIXED_CHILD_ROLE',
            'ERR_MULTIPLE_SUMMARIES',
            'ERR_ARROW_RARITY',
            'ERR_PART_DEPTH',
            'ERR_RENDER_OVERFLOW',
        }

        bad_fixtures = _get_bad_fixtures(fixtures_dir)
        assert bad_fixtures, "No bad fixtures found"

        # Test each bad fixture
        fixture_errors = set()
        for fixture_path in bad_fixtures:
            expected_error = _extract_error_from_filename(fixture_path.name)
            fixture_errors.add(expected_error)

            result = subprocess.run(
                ['python3', str(scripts_dir / 'kg_render.py'), str(fixture_path), '--validate-only'],
                capture_output=True,
                text=True
            )

            # Should exit with 2 (rejection)
            assert result.returncode == 2, (
                f"{fixture_path.name} should reject with exit 2, got {result.returncode}\n"
                f"stderr: {result.stderr}"
            )

            # stderr should contain KG-REJECT <ERROR_NAME>
            assert 'KG-REJECT' in result.stderr, (
                f"{fixture_path.name} stderr missing 'KG-REJECT': {result.stderr}"
            )
            assert expected_error in result.stderr, (
                f"{fixture_path.name} should reject with {expected_error}, "
                f"got: {result.stderr}"
            )

        # Verify fixture set covers all expected errors
        # (INTERNAL_LINT_FAILURE explicitly excluded as per contract)
        assert fixture_errors == expected_errors, (
            f"Fixture set incomplete:\n"
            f"Missing: {expected_errors - fixture_errors}\n"
            f"Extra: {fixture_errors - expected_errors}"
        )


# ============================================================================
# Test 2b: Malformed input gets a named error
# ============================================================================

class TestMalformedGraphs:
    """Each of these ended in "FATAL: <Python error>" with no error name."""

    @pytest.mark.parametrize("change,error", [
        (lambda g: [], 'ERR_SCHEMA'),
        (lambda g: None, 'ERR_SCHEMA'),
        (lambda g: g.pop('source_id') and g, 'ERR_SCHEMA'),
        (lambda g: {**g, 'nodes': None}, 'ERR_SCHEMA'),
        (lambda g: {**g, 'edges': {'from': 'c1'}}, 'ERR_SCHEMA'),
        (lambda g: {**g, 'nodes': g['nodes'] + ['c3']}, 'ERR_SCHEMA'),
        (lambda g: {**g, 'edges': g['edges'] + [None]}, 'ERR_SCHEMA'),
        (lambda g: g['nodes'][0].update(id=['c1']) or g, 'ERR_SCHEMA'),
        (lambda g: g['nodes'][0].update(text=5) or g, 'ERR_SCHEMA'),
        (lambda g: g['nodes'][0].update(type=['concept']) or g, 'ERR_SCHEMA'),
        (lambda g: g['edges'][0].update(to=['a1']) or g, 'ERR_SCHEMA'),
        (lambda g: g['nodes'][9].update(rank='1') or g, 'ERR_RANK'),
        (lambda g: g['nodes'][9].update(rank=[1]) or g, 'ERR_RANK'),
    ])
    def test_wrong_json_type(self, fixtures_dir, tmp_path, change, error):
        graph = json.loads((fixtures_dir / 'canonical.json').read_text(encoding='utf-8'))
        path = tmp_path / 'graph.json'
        path.write_text(json.dumps(change(graph)), encoding='utf-8')
        result = subprocess.run(
            ['python3', str(scripts_dir / 'kg_render.py'), str(path)], capture_output=True, text=True
        )
        assert result.returncode == 2
        assert result.stderr.startswith(f'KG-REJECT {error} '), result.stderr

    def test_file_that_is_not_utf8(self, tmp_path):
        path = tmp_path / 'graph.json'
        path.write_bytes(b'{"schema": "\xff"}')
        result = subprocess.run(
            ['python3', str(scripts_dir / 'kg.py'), str(path)], capture_output=True, text=True
        )
        assert result.returncode == 2
        assert result.stderr.startswith('KG-REJECT ERR_SCHEMA '), result.stderr

    def test_text_ranks_do_not_sort_as_text(self):
        """Ranks "1".."10" rendered in the order 1, 10, 2, ... with exit 0."""
        from kg import GraphError
        from kg_render import render
        graph = {
            'schema': 'nested-notes-kg/v1', 'source_id': 's',
            'nodes': [{'id': 'c', 'type': 'concept', 'text': 'Steps'}] + [
                {'id': f'p{i}', 'type': 'ordered-part', 'text': f'step {i}', 'rank': str(i)}
                for i in range(1, 11)],
            'edges': [{'from': 'c', 'to': f'p{i}', 'type': 'composed-of'} for i in range(1, 11)],
        }
        with pytest.raises(GraphError, match='ERR_RANK'):
            render(graph)


# ============================================================================
# Test 3: Golden byte-equality
# ============================================================================

class TestGoldenByteEquality:
    """Test that rendered output matches golden files byte-for-byte."""

    def test_golden_byte_equality(self, fixtures_dir, golden_dir):
        """
        test_golden_byte_equality: for each valid fixture × 3 levels,
        the rendered output must byte-equal the golden/<name>.<level>.md file.
        """
        valid_fixtures = _get_valid_fixtures(fixtures_dir)

        for fixture_path in valid_fixtures:
            fixture_name = fixture_path.stem  # Remove .json

            for level in ['skim', 'standard', 'deep']:
                golden_path = golden_dir / f"{fixture_name}.{level}.md"

                # Render at this level
                result = subprocess.run(
                    ['python3', str(scripts_dir / 'kg_render.py'),
                     str(fixture_path), '--level', level],
                    capture_output=True,
                    text=True
                )

                assert result.returncode == 0, (
                    f"{fixture_name} render at {level} failed:\n"
                    f"stderr: {result.stderr}"
                )

                rendered_output = result.stdout

                # Compare with golden
                assert golden_path.exists(), f"Golden file not found: {golden_path}"

                with open(golden_path, 'r', encoding='utf-8') as f:
                    golden_content = f.read()

                assert rendered_output == golden_content, (
                    f"{fixture_name}.{level} output differs from golden:\n"
                    f"Expected length: {len(golden_content)}, got: {len(rendered_output)}\n"
                    f"First diff at char: {next((i for i, (a, b) in enumerate(zip(golden_content, rendered_output)) if a != b), 'end')}\n"
                    f"Expected:\n{repr(golden_content[:200])}\n"
                    f"Got:\n{repr(rendered_output[:200])}"
                )


# ============================================================================
# Test 3b: The error names the same node on every run
# ============================================================================

class TestErrorOrder:
    """First error wins, in node-list order. It used to follow the hash seed."""

    @pytest.mark.parametrize("edges,error", [
        ([], 'ERR_ORPHAN'),
        ([('x0', 'x1'), ('x1', 'x2'), ('x2', 'x0')], 'ERR_CYCLE'),
    ])
    def test_first_node_in_the_list_is_named(self, tmp_path, edges, error):
        path = tmp_path / 'graph.json'
        path.write_text(json.dumps({
            'schema': 'nested-notes-kg/v1', 'source_id': 's',
            'nodes': [{'id': 'c', 'type': 'concept', 'text': 'Cache'}] + [
                {'id': f'x{i}', 'type': 'explanation', 'text': f'fact {i}'} for i in range(8)],
            'edges': [{'from': a, 'to': b, 'type': 'explains'} for a, b in edges],
        }), encoding='utf-8')
        for seed in ('0', '1', '2', '3'):
            result = subprocess.run(
                ['python3', str(scripts_dir / 'kg.py'), str(path)],
                capture_output=True, text=True, env={**os.environ, 'PYTHONHASHSEED': seed}
            )
            assert result.stderr.startswith(f'KG-REJECT {error} node=x0 '), result.stderr


# ============================================================================
# Test 4: Rendered output is lint-clean
# ============================================================================

class TestLintClean:
    """Test that all rendered outputs pass linting."""

    def test_lint_clean_by_construction(self, fixtures_dir, golden_dir):
        """
        test_lint_clean_by_construction: every rendered output (all valid fixtures × 3 levels)
        must pass lint_outline.lint_text with zero violations.
        """
        valid_fixtures = _get_valid_fixtures(fixtures_dir)

        for fixture_path in valid_fixtures:
            fixture_name = fixture_path.stem

            for level in ['skim', 'standard', 'deep']:
                golden_path = golden_dir / f"{fixture_name}.{level}.md"
                assert golden_path.exists(), f"Golden file not found: {golden_path}"

                with open(golden_path, 'r', encoding='utf-8') as f:
                    rendered_output = f.read()

                violations = lint_text(rendered_output)
                assert not violations, (
                    f"{fixture_name}.{level} has lint violations:\n"
                    f"{violations}"
                )


# ============================================================================
# Test 4b: Node text stays on its own line
# ============================================================================

class TestTextLineBreaks:
    """The one text "Reads\\n- Writes" rendered as two concepts, with exit 0."""

    @pytest.mark.parametrize("text", [
        'Reads\nWrites', 'Reads\r\nWrites', 'Reads\u2028Writes', ' Reads  Writes ',
    ])
    def test_whitespace_in_text_is_one_space(self, text):
        from kg_render import render
        graph = {
            'schema': 'nested-notes-kg/v1', 'source_id': 's',
            'nodes': [{'id': 'c', 'type': 'concept', 'text': text},
                      {'id': 'p', 'type': 'unordered-part', 'text': text}],
            'edges': [{'from': 'c', 'to': 'p', 'type': 'composed-of'}],
        }
        assert render(graph) == '```text\n- Reads Writes\n    A. Reads Writes\n```\n'

    def test_text_cannot_add_a_node(self):
        from kg_render import render
        graph = {
            'schema': 'nested-notes-kg/v1', 'source_id': 's',
            'nodes': [{'id': 'c', 'type': 'concept', 'text': 'Reads\n- Writes'}], 'edges': [],
        }
        assert render(graph) == '```text\n- Reads - Writes\n```\n'


# ============================================================================
# Test 5: Word count monotonicity
# ============================================================================

class TestWordcountMonotonicity:
    """Test that word counts are monotone: skim ≤ standard ≤ deep."""

    def test_wordcount_monotonicity(self, fixtures_dir, golden_dir):
        """
        test_wordcount_monotonicity: for each fixture, word count at skim level
        must be ≤ standard level, and standard ≤ deep level.
        """
        valid_fixtures = _get_valid_fixtures(fixtures_dir)

        for fixture_path in valid_fixtures:
            fixture_name = fixture_path.stem

            word_counts = {}
            for level in ['skim', 'standard', 'deep']:
                golden_path = golden_dir / f"{fixture_name}.{level}.md"
                assert golden_path.exists()

                with open(golden_path, 'r', encoding='utf-8') as f:
                    rendered_output = f.read()

                # Count words in the outline (excluding fence markers)
                lines = rendered_output.split('\n')
                outline_lines = [l for l in lines if l.strip() and not l.strip().startswith('```')]
                text = ' '.join(outline_lines)
                word_count = len(text.split())
                word_counts[level] = word_count

            # Check monotonicity
            assert word_counts['skim'] <= word_counts['standard'], (
                f"{fixture_name}: skim words ({word_counts['skim']}) > standard ({word_counts['standard']})"
            )
            assert word_counts['standard'] <= word_counts['deep'], (
                f"{fixture_name}: standard words ({word_counts['standard']}) > deep ({word_counts['deep']})"
            )


# ============================================================================
# Test 5b: More parts than the ladder has markers
# ============================================================================

class TestPartCount:
    """
    A part past the last numeral renders as "40. text", which is not a ladder
    marker: the linter reads it as more text of the part before. Unordered parts use the letters
    A to Z; the linter reads the ninth, "I.", as a letter in such a list.
    """

    @staticmethod
    def _graph(part_type, count):
        return {
            'schema': 'nested-notes-kg/v1', 'source_id': 's',
            'nodes': [{'id': 'c', 'type': 'concept', 'text': 'Parts'}] + [
                {'id': f'p{i}', 'type': part_type, 'text': f'part {i}', 'rank': i} for i in range(count)],
            'edges': [{'from': 'c', 'to': f'p{i}', 'type': 'composed-of'} for i in range(count)],
        }

    @pytest.mark.parametrize("part_type,limit", [('ordered-part', 39), ('unordered-part', 26)])
    def test_limit(self, part_type, limit):
        from kg import GraphError
        from kg_render import render, validate_renderable
        from lint_outline import _parse_outline
        rows = _parse_outline(render(self._graph(part_type, limit)))[0]
        assert len(rows) == limit + 1
        assert len({family for _, _, family, _, _ in rows[1:]}) == 1
        with pytest.raises(GraphError, match='ERR_PART_COUNT node=c '):
            validate_renderable(self._graph(part_type, limit + 1))


# ============================================================================
# Test 6: Canonical matches SKILL.md worked example
# ============================================================================

class TestCanonicalSkillMd:
    """Test canonical graph renders to match SKILL.md worked example."""

    def test_canonical_matches_skillmd_worked_example(self, fixtures_dir, skill_md_path):
        """
        test_canonical_matches_skillmd_worked_example: render canonical.json
        at standard level; extract the fence immediately following
        '## Worked example' in SKILL.md; compare contents WITHOUT fence delimiters.
        """
        canonical_path = fixtures_dir / 'canonical.json'
        assert canonical_path.exists(), "canonical.json not found"

        # Render canonical at standard level
        result = subprocess.run(
            ['python3', str(scripts_dir / 'kg_render.py'),
             str(canonical_path), '--level', 'standard'],
            capture_output=True,
            text=True
        )
        assert result.returncode == 0, f"Failed to render canonical: {result.stderr}"
        rendered = result.stdout

        # Extract the worked example from SKILL.md
        with open(skill_md_path, 'r', encoding='utf-8') as f:
            skill_content = f.read()

        # Find '## Worked example'
        worked_example_match = re.search(
            r'## Worked example\n+(.*?)(?=\n##|\Z)',
            skill_content,
            re.DOTALL
        )
        assert worked_example_match, "## Worked example section not found in SKILL.md"

        worked_example_section = worked_example_match.group(1)

        # Extract the fence from this section
        fence_match = re.search(
            r'```text\n(.*?)\n```',
            worked_example_section,
            re.DOTALL
        )
        assert fence_match, "Fence not found in ## Worked example section"

        skillmd_content = fence_match.group(1)

        # Compare: strip fence delimiters from rendered output
        # Extract content between ``` markers
        rendered_match = re.search(r'```text\n(.*?)\n```', rendered, re.DOTALL)
        assert rendered_match, "Rendered output missing fence markers"
        rendered_content = rendered_match.group(1)

        assert rendered_content == skillmd_content, (
            f"Canonical render does not match SKILL.md worked example:\n"
            f"Rendered:\n{repr(rendered_content[:200])}\n"
            f"Expected:\n{repr(skillmd_content[:200])}"
        )


# ============================================================================
# Test 6b: An explanation next to attributes
# ============================================================================

class TestExplanationBesideAttributes:
    """An explanation after sibling attributes broke R16: INTERNAL_LINT_FAILURE."""

    def test_explanation_renders_before_attributes(self):
        from kg_render import render
        graph = {
            'schema': 'nested-notes-kg/v1', 'source_id': 's',
            'nodes': [
                {'id': 'c', 'type': 'concept', 'text': 'Cache'},
                {'id': 'a1', 'type': 'attribute', 'text': 'Purpose'},
                {'id': 'a2', 'type': 'attribute', 'text': 'Limits'},
                {'id': 'x', 'type': 'explanation', 'text': 'holds recent reads'},
            ],
            'edges': [{'from': 'c', 'to': 'a1', 'type': 'has-attribute'},
                      {'from': 'c', 'to': 'a2', 'type': 'has-attribute'},
                      {'from': 'c', 'to': 'x', 'type': 'explains'}],
        }
        for level in ('standard', 'deep'):
            assert render(graph, level) == (
                '```text\n- Cache\n    ↪ holds recent reads\n    ▸ Purpose\n    ▸ Limits\n```\n'
            )


# ============================================================================
# Test 7: Double render byte stability
# ============================================================================

class TestDoubleRenderStable:
    """Test that rendering the same graph twice produces identical output."""

    def test_double_render_byte_stable(self, fixtures_dir):
        """
        test_double_render_byte_stable: render canonical.json twice at standard level,
        output must be byte-identical both times.
        """
        canonical_path = fixtures_dir / 'canonical.json'
        assert canonical_path.exists()

        outputs = []
        for _ in range(2):
            result = subprocess.run(
                ['python3', str(scripts_dir / 'kg_render.py'),
                 str(canonical_path), '--level', 'standard'],
                capture_output=True,
                text=True
            )
            assert result.returncode == 0
            outputs.append(result.stdout)

        assert outputs[0] == outputs[1], (
            "Double render produced different outputs (SC-004 violated)"
        )

    def test_width_variable_does_not_matter(self, fixtures_dir, monkeypatch):
        """
        Output is always wrapped at 64 columns, but the self-lint read
        STRUCTURED_GIST_WIDTH, so a narrow terminal rejected every long line.
        """
        from kg import load_graph
        from kg_render import render
        graph = load_graph(str(fixtures_dir / 'canonical.json'))
        monkeypatch.delenv('STRUCTURED_GIST_WIDTH', raising=False)
        expected = render(graph)
        monkeypatch.setenv('STRUCTURED_GIST_WIDTH', '40')
        assert render(graph) == expected


# ============================================================================
# Test 7b: --validate-only finds what rendering would refuse
# ============================================================================

class TestValidateOnlyMatchesRender:
    """
    --validate-only printed OK for these graphs. Rendering them then ended in
    "INTERNAL_LINT_FAILURE node=- : Self-lint found 1 violations", or in a line
    overflow.
    """

    @pytest.mark.parametrize("concept,attribute,explanation,expected", [
        ('Four stages', 'Limits', 'fact', 'ERR_TEXT_RULE node=c edge=- : R15: '),
        ('Cache', 'Why it fails', 'fact', 'ERR_TEXT_RULE node=a edge=- : R14: '),
        ('Cache', 'Cache', 'fact', 'ERR_TEXT_RULE node=a edge=- : R13: '),
        ('Cache', 'Limits', 'one fact; two facts; three facts', 'ERR_TEXT_RULE node=x edge=- : R9: '),
        ('Cache', 'Limits', 'long lead text ' * 5 + 'one fact; two facts; three facts',
         'ERR_TEXT_RULE node=x edge=- : R9: '),
        ('Cache', 'Slow since boot', 'fact', 'ERR_TEXT_RULE node=a edge=- : R12: '),
        ('Cache', 'Limits', 'x' * 60, 'ERR_RENDER_OVERFLOW node=x '),
    ])
    def test_named_error_in_both(self, tmp_path, concept, attribute, explanation, expected):
        path = tmp_path / 'graph.json'
        path.write_text(json.dumps({
            'schema': 'nested-notes-kg/v1', 'source_id': 's',
            'nodes': [{'id': 'c', 'type': 'concept', 'text': concept},
                      {'id': 'a', 'type': 'attribute', 'text': attribute},
                      {'id': 'x', 'type': 'explanation', 'text': explanation}],
            'edges': [{'from': 'c', 'to': 'a', 'type': 'has-attribute'},
                      {'from': 'a', 'to': 'x', 'type': 'explains'}],
        }), encoding='utf-8')
        for args in (['--validate-only'], ['--level', 'standard']):
            result = subprocess.run(
                ['python3', str(scripts_dir / 'kg_render.py'), str(path), *args],
                capture_output=True, text=True
            )
            assert result.returncode == 2
            assert result.stderr.startswith(f'KG-REJECT {expected}'), result.stderr

    @staticmethod
    def _reject(tmp_path, nodes, edges, *args):
        """Run the renderer on a graph it must refuse, return its message."""
        path = tmp_path / 'graph.json'
        path.write_text(json.dumps({
            'schema': 'nested-notes-kg/v1', 'source_id': 's',
            'nodes': [dict(zip(('id', 'type', 'text'), n)) for n in nodes],
            'edges': [dict(zip(('from', 'to', 'type'), e)) for e in edges],
        }), encoding='utf-8')
        result = subprocess.run(
            ['python3', str(scripts_dir / 'kg_render.py'), str(path), *args],
            capture_output=True, text=True
        )
        assert result.returncode == 2, result.stdout
        return result.stderr

    @pytest.mark.parametrize("args", [['--validate-only'], ['--level', 'deep']])
    def test_named_node_after_wrapped_nodes(self, tmp_path, args):
        """Each wrapped node before the bad one moved the reported node back."""
        long_text = 'reads are kept in memory for an hour and written to disk at night'
        stderr = self._reject(tmp_path, [
            ('c', 'concept', 'Cache'),
            ('p', 'unordered-part', 'first part'), ('x', 'explanation', long_text),
            ('q', 'unordered-part', 'second part'), ('y', 'explanation', long_text),
            ('d', 'concept', 'Queue'), ('a', 'attribute', 'Why it fails'),
            ('e', 'attribute', 'Limits'), ('z', 'explanation', 'last line'),
        ], [
            ('c', 'p', 'composed-of'), ('p', 'x', 'explains'),
            ('c', 'q', 'composed-of'), ('q', 'y', 'explains'),
            ('d', 'a', 'has-attribute'), ('d', 'e', 'has-attribute'), ('e', 'z', 'explains'),
        ], *args)
        assert stderr.startswith('KG-REJECT ERR_TEXT_RULE node=a edge=- : R14: '), stderr

    def test_validate_only_covers_the_deep_level(self, tmp_path):
        """The bad node sits under an explanation, so only the deep level shows it."""
        stderr = self._reject(tmp_path, [
            ('c', 'concept', 'Cache'), ('a', 'attribute', 'Limits'), ('b', 'attribute', 'Size'),
            ('x', 'explanation', 'holds recent reads'), ('p', 'unordered-part', 'one part'),
            ('y', 'explanation', 'one fact; two facts; three facts'),
        ], [
            ('c', 'a', 'has-attribute'), ('c', 'b', 'has-attribute'), ('a', 'x', 'explains'),
            ('x', 'p', 'composed-of'), ('p', 'y', 'explains'),
        ], '--validate-only')
        assert stderr.startswith('KG-REJECT ERR_TEXT_RULE node=y edge=- : R9: '), stderr


# ============================================================================
# Test 8: Reference kg-mode.md fences are lint-clean
# ============================================================================

class TestReferenceFences:
    """Test that all ```text fences in reference/kg-mode.md are lint-clean."""

    def test_kg_mode_reference_fences(self, reference_kg_mode_path):
        """
        test_kg_mode_reference_fences: extract every ```text fence in
        reference/kg-mode.md; each must lint cleanly via lint_outline.lint_text.
        (If there are no ```text fences, the test passes vacuously — every
        (zero) fence lints cleanly.)
        Also verify SKILL.md contains no language-tagged fences
        (every fence opener is ``` or ```text).
        """
        with open(reference_kg_mode_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Extract all ```text fences
        # Pattern: ```text\n...\n```
        pattern = r'```text\n(.*?)\n```'
        fences = re.findall(pattern, content, re.DOTALL)

        # Test each fence (if any exist; vacuously true if none)
        for fence_index, fence_content in enumerate(fences):
            # Each fence is an outline and must lint cleanly
            violations = lint_text(fence_content)
            assert not violations, (
                f"Fence {fence_index} in kg-mode.md has lint violations:\n"
                f"{violations}\n"
                f"Content:\n{fence_content[:200]}"
            )

    def test_skillmd_no_language_tags(self, skill_md_path):
        """
        Verify SKILL.md contains no language-tagged code fences.
        Every fence is either ``` or ```text (both representing outlines).
        """
        with open(skill_md_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Find any fenced blocks with language tags other than 'text'
        # Pattern: ```[language] where language is not empty and not 'text'
        bad_fence_pattern = r'```[a-z]+(?!text)'
        re.findall(bad_fence_pattern, content)

        # Also check for explicit language tags that aren't plain ``` or ```text
        explicit_pattern = r'^```(\w+)$'
        for line in content.split('\n'):
            match = re.match(explicit_pattern, line)
            if match and match.group(1) and match.group(1) != 'text':
                pytest.fail(
                    f"SKILL.md contains language-tagged fence: {line}\n"
                    f"All fences must be ``` or ```text"
                )


# ============================================================================
# Helper to ensure scripts_dir is available
# ============================================================================

scripts_dir = Path(__file__).parent.parent / 'scripts'


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
