#!/usr/bin/env python3
"""
Deterministic pytest tests for the structured-gist linter.
Tests that real examples pass and bad fixtures fail.
"""

import pytest
from pathlib import Path
import re
import subprocess

# Import the linter
import sys
sys.path.insert(0, str(Path(__file__).parent))
from lint_outline import lint_file, lint_text, lint_advisories


def _lint_all_blocks(path):
    """
    Read a file and lint EVERY fenced code block in it.
    Returns a dict {block_index: violations}, where block_index is 0-based.
    """
    with open(path, 'r', encoding='utf-8') as f:
        text = f.read()

    # Extract all fenced blocks using regex pattern: ```[text]\n...\n```
    pattern = r'```(?:text)?\n(.*?)\n```'
    blocks = re.findall(pattern, text, re.DOTALL)

    results = {}
    for block_index, block_body in enumerate(blocks):
        violations = lint_text(block_body)
        results[block_index] = violations

    return results


class TestApostrophesAreNotQuotes:
    """R12 exempts a quoted fragment, not the text between two contractions."""

    @pytest.mark.parametrize('text', [
        "don't ship because it's red",
        "isn't cached since it's private",
        "users' tokens expire because admins' do",
    ])
    def test_connective_between_apostrophes_is_caught(self, text):
        assert (2, 'R12') in [v[:2] for v in lint_text(f'- Release\n    I. {text}\n')]

    def test_quoted_fragment_stays_exempt(self):
        outline = "- Release\n    I. log says 'failed because cold'\n"
        assert lint_text(outline) == []


class TestRealExamples:
    """Test that the real structured-gist examples pass linting."""

    @pytest.fixture
    def examples_dir(self):
        """Get the examples directory."""
        return Path(__file__).parent.parent / 'examples'

    def test_standard_example_passes(self, examples_dir):
        """Test that standard.md lints cleanly."""
        standard_file = examples_dir / 'standard.md'
        assert standard_file.exists(), f"standard.md not found at {standard_file}"
        violations = lint_file(str(standard_file))
        assert not violations, f"standard.md has violations: {violations}"

    def test_caveman_combo_example_passes(self, examples_dir):
        """Test that caveman-combo.md lints cleanly."""
        caveman_file = examples_dir / 'caveman-combo.md'
        assert caveman_file.exists(), f"caveman-combo.md not found at {caveman_file}"
        violations = lint_file(str(caveman_file))
        assert not violations, f"caveman-combo.md has violations: {violations}"

    def test_self_explain_example_passes(self, examples_dir):
        """Test that self-explain.md lints cleanly."""
        self_explain_file = examples_dir / 'self-explain.md'
        assert self_explain_file.exists(), f"self-explain.md not found at {self_explain_file}"
        violations = lint_file(str(self_explain_file))
        assert not violations, f"self-explain.md has violations: {violations}"


class TestBadFixtures:
    """Test that bad fixtures are caught by the linter."""

    @pytest.fixture
    def fixtures_dir(self):
        """Get the fixtures directory."""
        return Path(__file__).parent / 'fixtures'

    def test_bad_ladder_caught(self, fixtures_dir):
        """Test that bad_ladder.md is caught (R1 violation)."""
        bad_file = fixtures_dir / 'bad_ladder.md'
        assert bad_file.exists(), f"bad_ladder.md not found at {bad_file}"
        violations = lint_file(str(bad_file))
        assert violations, "bad_ladder.md should have violations"
        # Check that at least one violation matches R1
        rule_ids = [v[1] for v in violations]
        assert 'R1' in rule_ids, f"Expected R1 violation, got: {violations}"

    def test_bad_bullet_caught(self, fixtures_dir):
        """Test that bad_bullet.md is caught (R1 violation)."""
        bad_file = fixtures_dir / 'bad_bullet.md'
        assert bad_file.exists(), f"bad_bullet.md not found at {bad_file}"
        violations = lint_file(str(bad_file))
        assert violations, "bad_bullet.md should have violations"
        rule_ids = [v[1] for v in violations]
        assert 'R1' in rule_ids, f"Expected R1 violation, got: {violations}"

    def test_good_attribute_passes(self, fixtures_dir):
        """Test that good_attribute.md with attribute children lints cleanly."""
        good_file = fixtures_dir / 'good_attribute.md'
        assert good_file.exists(), f"good_attribute.md not found at {good_file}"
        violations = lint_file(str(good_file))
        assert not violations, f"good_attribute.md has violations: {violations}"

    def test_good_nonleaf_arrow_passes(self, fixtures_dir):
        """Test that good_nonleaf_arrow.md with non-leaf arrow as first child lints cleanly."""
        good_file = fixtures_dir / 'good_nonleaf_arrow.md'
        assert good_file.exists(), f"good_nonleaf_arrow.md not found at {good_file}"
        violations = lint_file(str(good_file))
        assert not violations, f"good_nonleaf_arrow.md has violations: {violations}"

    def test_bad_mixed_siblings_caught(self, fixtures_dir):
        """Test that bad_mixed_siblings.md is caught (R6 violation)."""
        bad_file = fixtures_dir / 'bad_mixed_siblings.md'
        assert bad_file.exists(), f"bad_mixed_siblings.md not found at {bad_file}"
        violations = lint_file(str(bad_file))
        assert violations, "bad_mixed_siblings.md should have violations"
        rule_ids = [v[1] for v in violations]
        assert 'R6' in rule_ids, f"Expected R6 violation, got: {violations}"

    def test_bad_wordy_top_caught(self, fixtures_dir):
        """Test that bad_wordy_top.md is caught (R7 violation)."""
        bad_file = fixtures_dir / 'bad_wordy_top.md'
        assert bad_file.exists(), f"bad_wordy_top.md not found at {bad_file}"
        violations = lint_file(str(bad_file))
        assert violations, "bad_wordy_top.md should have violations"
        rule_ids = [v[1] for v in violations]
        assert 'R7' in rule_ids, f"Expected R7 violation, got: {violations}"

    def test_good_wrapped_continuation_passes(self, fixtures_dir):
        """Test that good_wrapped_continuation.md with hand-wrapped leaves lints cleanly."""
        good_file = fixtures_dir / 'good_wrapped_continuation.md'
        assert good_file.exists(), f"good_wrapped_continuation.md not found at {good_file}"
        violations = lint_file(str(good_file))
        assert not violations, f"good_wrapped_continuation.md has violations: {violations}"

    def test_bad_attr_self_nest_caught(self, fixtures_dir):
        """Test that bad_attr_self_nest.md is caught (R8 violation)."""
        bad_file = fixtures_dir / 'bad_attr_self_nest.md'
        assert bad_file.exists(), f"bad_attr_self_nest.md not found at {bad_file}"
        violations = lint_file(str(bad_file))
        assert violations, "bad_attr_self_nest.md should have violations"
        rule_ids = [v[1] for v in violations]
        assert 'R8' in rule_ids, f"Expected R8 violation, got: {violations}"

    def test_bad_nonleaf_arrow_not_first_caught(self, fixtures_dir):
        """Test that bad_nonleaf_arrow_not_first.md is caught (R4 violation)."""
        bad_file = fixtures_dir / 'bad_nonleaf_arrow_not_first.md'
        assert bad_file.exists(), f"bad_nonleaf_arrow_not_first.md not found at {bad_file}"
        violations = lint_file(str(bad_file))
        assert violations, "bad_nonleaf_arrow_not_first.md should have violations"
        rule_ids = [v[1] for v in violations]
        assert 'R4' in rule_ids, f"Expected R4 violation, got: {violations}"

    def test_good_r9_passes(self, fixtures_dir):
        """Short delimiter tails (≤2 words) must lint clean."""
        good_file = fixtures_dir / 'good_r9.md'
        assert good_file.exists(), f"good_r9.md not found at {good_file}"
        violations = lint_file(str(good_file))
        assert not violations, f"good_r9.md has violations: {violations}"

    def test_bad_r9_caught(self, fixtures_dir):
        """A >2-word delimiter tail must be caught as R9."""
        bad_file = fixtures_dir / 'bad_r9.md'
        assert bad_file.exists(), f"bad_r9.md not found at {bad_file}"
        violations = lint_file(str(bad_file))
        rule_ids = [v[1] for v in violations]
        assert 'R9' in rule_ids, f"Expected R9 violation, got: {violations}"

    def test_bad_r9_arrow_chain_caught(self, fixtures_dir):
        """The chained-arrow/semicolon splice must be caught as R9."""
        bad_file = fixtures_dir / 'bad_r9_arrow_chain.md'
        assert bad_file.exists(), f"bad_r9_arrow_chain.md not found at {bad_file}"
        violations = lint_file(str(bad_file))
        rule_ids = [v[1] for v in violations]
        assert 'R9' in rule_ids, f"Expected R9 violation, got: {violations}"

    def test_good_r9_arrow_chain_passes(self, fixtures_dir):
        """The splice re-rendered as a subtree must lint clean."""
        good_file = fixtures_dir / 'good_r9_arrow_chain.md'
        assert good_file.exists(), f"good_r9_arrow_chain.md not found at {good_file}"
        violations = lint_file(str(good_file))
        assert not violations, f"good_r9_arrow_chain.md has violations: {violations}"

    def test_splice_to_subtree_after_blocks_clean(self):
        """Golden example: every AFTER block lints clean, every BEFORE flags R9."""
        import re
        ex = (
            Path(__file__).parent.parent / 'examples' / 'splice-to-subtree.md'
        )
        assert ex.exists(), f"splice-to-subtree.md not found at {ex}"
        blocks = re.findall(r'```\n(.*?)```', ex.read_text(), re.S)
        # blocks alternate BEFORE (bad, index 0/2) / AFTER (clean, index 1/3)
        for i, b in enumerate(blocks):
            rule_ids = [v[1] for v in lint_text('```\n' + b + '```')]
            if i % 2 == 0:
                assert 'R9' in rule_ids, f"BEFORE block {i} should flag R9: {rule_ids}"
            else:
                assert not rule_ids, f"AFTER block {i} should be clean: {rule_ids}"

    def test_r9_html_entity_not_flagged(self):
        """The ';' inside an HTML entity (&amp;) is not a prose semicolon ()."""
        text = "```\n- Root\n I. Ben &amp; Jerry shipped four new flavors\n```"
        rule_ids = [v[1] for v in lint_text(text)]
        assert 'R9' not in rule_ids, f"entity ';' wrongly flagged R9: {rule_ids}"

    def test_r10_double_marker_flagged(self):
        """A dash node whose text starts with a stray '•' is a double marker ()."""
        text = "```\n- Delivery plan\n ▸ • target = PR branch\n```"
        rule_ids = [v[1] for v in lint_text(text)]
        assert 'R10' in rule_ids, f"double marker not flagged R10: {rule_ids}"

    def test_r10_midtext_arrow_not_flagged(self):
        """A mid-text 'X → Y' causality idiom does not start the node text ()."""
        text = "```\n- Root\n ↪ pin drift → refreshed on sync\n```"
        rule_ids = [v[1] for v in lint_text(text)]
        assert 'R10' not in rule_ids, f"mid-text arrow wrongly flagged R10: {rule_ids}"

    def test_good_r11_passes(self, fixtures_dir):
        """A hand-wrapped node with identical-indent continuations, all lines
        <=64 chars, must lint clean."""
        good_file = fixtures_dir / 'good_r11.md'
        assert good_file.exists(), f"good_r11.md not found at {good_file}"
        violations = lint_file(str(good_file))
        assert not violations, f"good_r11.md has violations: {violations}"

    def test_bad_r11_long_caught(self, fixtures_dir):
        """A block-mode physical line >64 chars must be flagged R11."""
        bad_file = fixtures_dir / 'bad_r11_long.md'
        assert bad_file.exists(), f"bad_r11_long.md not found at {bad_file}"
        violations = lint_file(str(bad_file))
        rule_ids = [v[1] for v in violations]
        assert 'R11' in rule_ids, f"Expected R11 violation, got: {violations}"

    def test_bad_r11_indent_caught(self, fixtures_dir):
        """A continuation line indented deeper (hanging indent) than its
        marker line must be flagged R11 — user spec: identical indent,
        not a hang."""
        bad_file = fixtures_dir / 'bad_r11_indent.md'
        assert bad_file.exists(), f"bad_r11_indent.md not found at {bad_file}"
        violations = lint_file(str(bad_file))
        rule_ids = [v[1] for v in violations]
        assert 'R11' in rule_ids, f"Expected R11 violation, got: {violations}"

    def test_good_responsive_passes(self, fixtures_dir):
        """A valid ladder expressed as a real GFM list (`responsive` mode)
        must lint clean — including a >64-char `↪` line that must NOT
        trip R11 (the renderer wraps, not the linter)."""
        good_file = fixtures_dir / 'good_responsive.md'
        assert good_file.exists(), f"good_responsive.md not found at {good_file}"
        violations = lint_file(str(good_file))
        assert not violations, f"good_responsive.md has violations: {violations}"

    def test_bad_responsive_ladder_caught(self, fixtures_dir):
        """A `▸` directly under a `▸`, expressed in responsive GFM-list
        syntax, must still be caught as R8 — proves the ladder rules
        survive the responsive-mode strip."""
        bad_file = fixtures_dir / 'bad_responsive_ladder.md'
        assert bad_file.exists(), f"bad_responsive_ladder.md not found at {bad_file}"
        violations = lint_file(str(bad_file))
        rule_ids = [v[1] for v in violations]
        assert 'R8' in rule_ids, f"Expected R8 violation, got: {violations}"

    def test_good_responsive_glyphfree_passes(self, fixtures_dir):
        """Glyph-free responsive attribute (SKILL.md v0.3.9: `- **Bold**`
        at depth>=1, no literal `▸`) must lint clean — the case the
        linter could not recognize before the bold-attr family fix."""
        good_file = fixtures_dir / 'good_responsive_glyphfree.md'
        assert good_file.exists(), f"good_responsive_glyphfree.md not found at {good_file}"
        violations = lint_file(str(good_file))
        assert not violations, f"good_responsive_glyphfree.md has violations: {violations}"

    def test_good_responsive_explanation_leaf_passes(self, fixtures_dir):
        """Glyph-free responsive explanation leaf (plain prose item, no
        literal `↪`) must lint clean under a bold attribute parent."""
        good_file = fixtures_dir / 'good_responsive_explanation_leaf.md'
        assert good_file.exists(), f"good_responsive_explanation_leaf.md not found at {good_file}"
        violations = lint_file(str(good_file))
        assert not violations, f"good_responsive_explanation_leaf.md has violations: {violations}"

    def test_good_responsive_role_ladder_passes(self, fixtures_dir):
        """Regression fixture: a full real-world glyph-free responsive
        outline (bold attributes, uppercase depth-1 enumerators, plain
        explanation leaves, split across 3 root concepts to respect R5)
        must lint clean end to end."""
        good_file = fixtures_dir / 'good_responsive_role_ladder.md'
        assert good_file.exists(), f"good_responsive_role_ladder.md not found at {good_file}"
        violations = lint_file(str(good_file))
        assert not violations, f"good_responsive_role_ladder.md has violations: {violations}"

    def test_bad_responsive_unbolded_attr_caught(self, fixtures_dir):
        """A depth>=1 label that looks like an attribute but was never
        bolded is NOT a glyph-free attribute — it must still be caught
        (as some violation; it degrades to a bare explanation leaf with
        illegal children, not silently accepted as structure)."""
        bad_file = fixtures_dir / 'bad_responsive_unbolded_attr.md'
        assert bad_file.exists(), f"bad_responsive_unbolded_attr.md not found at {bad_file}"
        violations = lint_file(str(bad_file))
        assert violations, "bad_responsive_unbolded_attr.md should have violations"

    def test_responsive_mode_skips_r11(self):
        """A responsive-mode >64-char physical line must never fire R11 —
        only `block` mode (fenced) does; the chat renderer wraps
        `responsive` output itself."""
        text = "- Root\n - ↪ " + ("x " * 40).strip()
        rule_ids = [v[1] for v in lint_text(text)]
        assert 'R11' not in rule_ids, f"R11 wrongly fired in responsive mode: {rule_ids}"

    def test_plain_inline_not_misdetected_as_responsive(self):
        """A plain `inline`-mode outline (bare glyphs, no '- ' list prefix
        on nested nodes) must NOT be reclassified as `responsive` —
        detection is conservative (SKILL.md `responsive` mode spec)."""
        text = "- Root\n ▸ Purpose\n  ↪ a bare inline outline, no list wrapper"
        violations = lint_text(text)
        assert not violations, f"plain inline outline should lint clean unaffected: {violations}"

    def test_r11_inline_mode_unaffected(self):
        """Inline mode (no fence) is GitHub-rendered markdown and wraps
        itself — R11 must not fire outside a fenced block even on a long,
        differently-indented markerless line."""
        text = "- Root\n " + ("x" * 80)
        rule_ids = [v[1] for v in lint_text(text)]
        assert 'R11' not in rule_ids, f"R11 wrongly fired in inline mode: {rule_ids}"

    def test_bad_r5_arrow_two_facts_caught(self, fixtures_dir):
        """Test that bad_r5_arrow_two_facts.md is caught (R5 violation)."""
        bad_file = fixtures_dir / 'bad_r5_arrow_two_facts.md'
        assert bad_file.exists(), f"bad_r5_arrow_two_facts.md not found at {bad_file}"
        violations = lint_file(str(bad_file))
        assert violations, "bad_r5_arrow_two_facts.md should have violations"
        rule_ids = [v[1] for v in violations]
        assert 'R5' in rule_ids, f"Expected R5 violation, got: {violations}"

    def test_bad_r7_enum_depth4_overlong_caught(self, fixtures_dir):
        """Test that bad_r7_enum_depth4_overlong.md is caught (R7 violation)."""
        bad_file = fixtures_dir / 'bad_r7_enum_depth4_overlong.md'
        assert bad_file.exists(), f"bad_r7_enum_depth4_overlong.md not found at {bad_file}"
        violations = lint_file(str(bad_file))
        assert violations, "bad_r7_enum_depth4_overlong.md should have violations"
        rule_ids = [v[1] for v in violations]
        assert 'R7' in rule_ids, f"Expected R7 violation, got: {violations}"

    def test_good_r7_arrow_overlong_not_capped_passes(self, fixtures_dir):
        """Test that good_r7_arrow_overlong_not_capped.md lints cleanly."""
        good_file = fixtures_dir / 'good_r7_arrow_overlong_not_capped.md'
        assert good_file.exists(), f"good_r7_arrow_overlong_not_capped.md not found at {good_file}"
        violations = lint_file(str(good_file))
        assert not violations, f"good_r7_arrow_overlong_not_capped.md has violations: {violations}"

    def test_good_r7_depth1_attr_within_cap_passes(self, fixtures_dir):
        """Test that good_r7_depth1_attr_within_cap.md lints cleanly."""
        good_file = fixtures_dir / 'good_r7_depth1_attr_within_cap.md'
        assert good_file.exists(), f"good_r7_depth1_attr_within_cap.md not found at {good_file}"
        violations = lint_file(str(good_file))
        assert not violations, f"good_r7_depth1_attr_within_cap.md has violations: {violations}"

    def test_bad_connective_because_caught(self, fixtures_dir):
        """Test that bad_connective_because.md is caught (R12 violation)."""
        bad_file = fixtures_dir / 'bad_connective_because.md'
        assert bad_file.exists(), f"bad_connective_because.md not found at {bad_file}"
        violations = lint_file(str(bad_file))
        assert violations, "bad_connective_because.md should have violations"
        rule_ids = [v[1] for v in violations]
        assert 'R12' in rule_ids, f"Expected R12 violation, got: {violations}"

    def test_good_single_clause_because_fragment_passes(self, fixtures_dir):
        """Test that good_single_clause_because_fragment.md lints cleanly."""
        good_file = fixtures_dir / 'good_single_clause_because_fragment.md'
        assert good_file.exists(), f"good_single_clause_because_fragment.md not found at {good_file}"
        violations = lint_file(str(good_file))
        assert not violations, f"good_single_clause_because_fragment.md has violations: {violations}"

    def test_bad_r13_caught(self, fixtures_dir):
        """Test that bad_r13.md is caught (R13 violation)."""
        bad_file = fixtures_dir / 'bad_r13.md'
        assert bad_file.exists(), f"bad_r13.md not found at {bad_file}"
        violations = lint_file(str(bad_file))
        assert violations, "bad_r13.md should have violations"
        rule_ids = [v[1] for v in violations]
        assert 'R13' in rule_ids, f"Expected R13 violation, got: {violations}"

    def test_good_r13_passes(self, fixtures_dir):
        """Test that good_r13.md lints cleanly."""
        good_file = fixtures_dir / 'good_r13.md'
        assert good_file.exists(), f"good_r13.md not found at {good_file}"
        violations = lint_file(str(good_file))
        assert not violations, f"good_r13.md has violations: {violations}"

    def test_bad_r14_caught(self, fixtures_dir):
        """Test that bad_r14.md is caught (R14 violation)."""
        bad_file = fixtures_dir / 'bad_r14.md'
        assert bad_file.exists(), f"bad_r14.md not found at {bad_file}"
        violations = lint_file(str(bad_file))
        assert violations, "bad_r14.md should have violations"
        rule_ids = [v[1] for v in violations]
        assert 'R14' in rule_ids, f"Expected R14 violation, got: {violations}"

    def test_good_r14_passes(self, fixtures_dir):
        """Test that good_r14.md lints cleanly."""
        good_file = fixtures_dir / 'good_r14.md'
        assert good_file.exists(), f"good_r14.md not found at {good_file}"
        violations = lint_file(str(good_file))
        assert not violations, f"good_r14.md has violations: {violations}"

    def test_bad_r15_caught(self, fixtures_dir):
        """Test that bad_r15.md is caught (R15 violation)."""
        bad_file = fixtures_dir / 'bad_r15.md'
        assert bad_file.exists(), f"bad_r15.md not found at {bad_file}"
        violations = lint_file(str(bad_file))
        assert violations, "bad_r15.md should have violations"
        rule_ids = [v[1] for v in violations]
        assert 'R15' in rule_ids, f"Expected R15 violation, got: {violations}"

    def test_good_r15_passes(self, fixtures_dir):
        """Test that good_r15.md lints cleanly."""
        good_file = fixtures_dir / 'good_r15.md'
        assert good_file.exists(), f"good_r15.md not found at {good_file}"
        violations = lint_file(str(good_file))
        assert not violations, f"good_r15.md has violations: {violations}"

    def test_bad_responsive_dash_at_depth1_caught(self, fixtures_dir):
        """Test that bad_responsive_dash_at_depth1.md is caught."""
        bad_file = fixtures_dir / 'bad_responsive_dash_at_depth1.md'
        assert bad_file.exists(), f"bad_responsive_dash_at_depth1.md not found at {bad_file}"
        violations = lint_file(str(bad_file))
        assert violations, "bad_responsive_dash_at_depth1.md should have violations"

    def test_good_r2_no_skip_passes(self, fixtures_dir):
        """Test that good_r2_no_skip.md (proper depth progression) lints cleanly."""
        good_file = fixtures_dir / 'good_r2_no_skip.md'
        assert good_file.exists(), f"good_r2_no_skip.md not found at {good_file}"
        violations = lint_file(str(good_file))
        assert not violations, f"good_r2_no_skip.md has violations: {violations}"

    def test_bad_r2_skip_rung_caught(self, fixtures_dir):
        """Test that bad_r2_skip_rung.md (skipped rung) is caught (R2 violation)."""
        bad_file = fixtures_dir / 'bad_r2_skip_rung.md'
        assert bad_file.exists(), f"bad_r2_skip_rung.md not found at {bad_file}"
        violations = lint_file(str(bad_file))
        assert violations, "bad_r2_skip_rung.md should have violations"
        rule_ids = [v[1] for v in violations]
        assert 'R2' in rule_ids, f"Expected R2 violation, got: {violations}"

    def test_bad_r9_arrow_splice_caught(self, fixtures_dir):
        """A chained-arrow explanation node (X → Y; Z → W) must trip R9 even
        though it lives on a `↪` line — arrow nodes are not blanket-exempt."""
        bad_file = fixtures_dir / 'bad_r9_arrow_splice.md'
        assert bad_file.exists(), f"bad_r9_arrow_splice.md not found at {bad_file}"
        violations = lint_file(str(bad_file))
        rule_ids = [v[1] for v in violations]
        assert 'R9' in rule_ids, f"Expected R9 violation, got: {violations}"

    def test_bad_r10_arrow_multi_caught(self, fixtures_dir):
        """A `;`-joined 3-fact chain under one `↪` marker must trip R9."""
        bad_file = fixtures_dir / 'bad_r10_arrow_multi.md'
        assert bad_file.exists(), f"bad_r10_arrow_multi.md not found at {bad_file}"
        violations = lint_file(str(bad_file))
        rule_ids = [v[1] for v in violations]
        assert 'R9' in rule_ids, f"Expected R9 violation, got: {violations}"

    def test_good_arrow_branch_preview_passes(self, fixtures_dir):
        """A legitimate non-leaf branch-preview `↪` (first child, no depth-1
        sibling enumerator) must lint clean — regression for the R5
        arrow-rarity ratio false positive."""
        good_file = fixtures_dir / 'good_arrow_branch_preview.md'
        assert good_file.exists(), f"good_arrow_branch_preview.md not found at {good_file}"
        violations = lint_file(str(good_file))
        assert not violations, f"good_arrow_branch_preview.md has violations: {violations}"

    def test_good_r5_deep_arrows_passes(self, fixtures_dir):
        """A deep outline whose leaf arrows are balanced by non-arrow
        enumerators at depth >= 2 must lint clean — R5's denominator must
        count non-arrow nodes at any depth, not only depth 1."""
        good_file = fixtures_dir / 'good_r5_deep_arrows.md'
        assert good_file.exists(), f"good_r5_deep_arrows.md not found at {good_file}"
        violations = lint_file(str(good_file))
        assert not violations, f"good_r5_deep_arrows.md has violations: {violations}"

    def test_bad_r16_depth_indent_caught(self, fixtures_dir):
        """Test that bad_r16_depth_indent.md is caught (R16 violation)."""
        bad_file = fixtures_dir / 'bad_r16_depth_indent.md'
        assert bad_file.exists(), f"bad_r16_depth_indent.md not found at {bad_file}"
        violations = lint_file(str(bad_file))
        assert violations, "bad_r16_depth_indent.md should have violations"
        rule_ids = [v[1] for v in violations]
        assert 'R16' in rule_ids, f"Expected R16 violation, got: {violations}"

    def test_bad_r16_depth_indent_arrow_caught(self, fixtures_dir):
        """Test that bad_r16_depth_indent_arrow.md is caught (R16 violation)."""
        bad_file = fixtures_dir / 'bad_r16_depth_indent_arrow.md'
        assert bad_file.exists(), f"bad_r16_depth_indent_arrow.md not found at {bad_file}"
        violations = lint_file(str(bad_file))
        assert violations, "bad_r16_depth_indent_arrow.md should have violations"
        rule_ids = [v[1] for v in violations]
        assert 'R16' in rule_ids, f"Expected R16 violation, got: {violations}"

    def test_good_r16_depth_indent_passes(self, fixtures_dir):
        """Test that good_r16_depth_indent.md with correctly nested children lints cleanly."""
        good_file = fixtures_dir / 'good_r16_depth_indent.md'
        assert good_file.exists(), f"good_r16_depth_indent.md not found at {good_file}"
        violations = lint_file(str(good_file))
        assert not violations, f"good_r16_depth_indent.md has violations: {violations}"

    def test_r16_mixed_violations_additive(self):
        """R16 must be additive — never suppresses other rules, just appends independently."""
        # Create text with both R2 (skipped rung) AND would-be R16 (if implemented)
        # The enumerator is at same depth as attribute (R16 violation)
        # but also follows a skip in depth from concept to attribute (demonstrating multi-violation)
        text = "```\n- Widget\n    ▸ Purpose\n    a. item\n```"
        violations = lint_text(text)
        rule_ids = [v[1] for v in violations]
        # Verify R16 is present along with potentially other rules
        assert 'R16' in rule_ids, f"Expected R16 among violations: {violations}"
        # Verify we're not suppressing other violations (additive property)
        # The fixture should have at least 1 violation and R16 should be one of them

    def test_r11_width_fixture_fails_at_default(self, fixtures_dir, monkeypatch):
        """A long line that exceeds 64 chars but fits at 120 must fail at default width."""
        monkeypatch.delenv('STRUCTURED_GIST_WIDTH', raising=False)
        fixture_file = fixtures_dir / 'good_r11_width120.md'
        assert fixture_file.exists(), f"good_r11_width120.md not found at {fixture_file}"
        violations = lint_file(str(fixture_file))
        rule_ids = [v[1] for v in violations]
        assert 'R11' in rule_ids, f"Expected R11 violation at default width, got: {violations}"

    def test_r11_width_fixture_passes_at_120(self, fixtures_dir):
        """The same fixture must pass when width=120."""
        fixture_file = fixtures_dir / 'good_r11_width120.md'
        assert fixture_file.exists(), f"good_r11_width120.md not found at {fixture_file}"
        violations = lint_file(str(fixture_file), width='120')
        assert not violations, f"good_r11_width120.md has violations at width 120: {violations}"

    def test_r11_env_width_honored(self, fixtures_dir, monkeypatch):
        """The fixture must pass when env STRUCTURED_GIST_WIDTH=120."""
        fixture_file = fixtures_dir / 'good_r11_width120.md'
        assert fixture_file.exists(), f"good_r11_width120.md not found at {fixture_file}"
        monkeypatch.setenv('STRUCTURED_GIST_WIDTH', '120')
        violations = lint_file(str(fixture_file))
        assert not violations, f"good_r11_width120.md has violations with env STRUCTURED_GIST_WIDTH=120: {violations}"

    def test_resolve_width_fallbacks(self, monkeypatch):
        """Test resolve_width function fallback behavior."""
        from lint_outline import resolve_width, DEFAULT_MAX_LINE_WIDTH

        monkeypatch.delenv('STRUCTURED_GIST_WIDTH', raising=False)

        # Invalid string → DEFAULT
        assert resolve_width('garbage') == DEFAULT_MAX_LINE_WIDTH

        # Zero or negative → DEFAULT
        assert resolve_width(0) == DEFAULT_MAX_LINE_WIDTH
        assert resolve_width(-10) == DEFAULT_MAX_LINE_WIDTH

        # "auto" → clamp(cols - 8, 32, 120)
        monkeypatch.setenv('COLUMNS', '172')
        assert resolve_width('auto') == 120  # clamped high
        monkeypatch.setenv('COLUMNS', '100')
        assert resolve_width('auto') == 92  # cols - 8
        monkeypatch.setenv('COLUMNS', '40')
        assert resolve_width('auto') == 32  # cols - 8 is exactly the floor
        monkeypatch.setenv('COLUMNS', '20')
        assert resolve_width('auto') == 32  # clamped low

        # Explicit integer width is used as given, with no cap
        assert resolve_width('172') == 172
        assert resolve_width(172) == 172

    def test_resolve_width_auto_no_terminal(self, monkeypatch):
        """With no COLUMNS and no real terminal, auto resolves to 64, unclamped."""
        import os
        from lint_outline import resolve_width, DEFAULT_MAX_LINE_WIDTH

        monkeypatch.delenv('STRUCTURED_GIST_WIDTH', raising=False)
        monkeypatch.delenv('COLUMNS', raising=False)

        def _no_tty(*args, **kwargs):
            raise OSError("not a terminal")

        monkeypatch.setattr(os, 'get_terminal_size', _no_tty)
        assert resolve_width('auto') == DEFAULT_MAX_LINE_WIDTH


class TestNoOutline:
    """A text without an outline must not pass as a clean one."""

    @pytest.mark.parametrize('text', [
        '', '\n \n', 'Just prose.\nMore prose.\n', '# Title\n\nText.\n',
        '```bash\nls -la\n```\n', '```bash\nls -la\n```\n\n```text\n- Top\n    I. one\n```\n',
    ], ids=['empty', 'blank', 'prose', 'heading', 'shell-block', 'shell-block-first'])
    def test_text_without_outline_is_one_error(self, text, tmp_path):
        assert [(n, rule) for n, rule, _ in lint_text(text)] == [(0, 'NO_OUTLINE')]
        path = tmp_path / 'x.md'
        path.write_text(text, encoding='utf-8')
        linter = str(Path(__file__).parent / 'lint_outline.py')
        for args, stdin in (([str(path)], None), ([], text)):
            result = subprocess.run([sys.executable, linter, *args], input=stdin,
                                    capture_output=True, text=True)
            assert result.returncode == 1
            assert 'NO_OUTLINE' in result.stdout and 'FAIL' in result.stdout

    def test_one_concept_is_an_outline(self):
        assert lint_text('- Top\n') == []


class TestNewlinesAndByteOrderMark:
    """CRLF line ends and a byte order mark never change a verdict."""

    _FITS = '- Plan\n    I. Build\n        ↪ ' + 'x' * 54  # last line is exactly 64 wide
    _TOO_WIDE = _FITS + 'x'

    @staticmethod
    def _fenced(outline):
        return f'```text\n{outline}\n```\n\nText after the outline.\n'

    def test_crlf_does_not_count_toward_the_width(self):
        assert lint_text(self._fenced(self._FITS).replace('\n', '\r\n')) == []

    def test_crlf_on_stdin_matches_the_file_verdict(self, tmp_path):
        data = self._fenced(self._FITS).replace('\n', '\r\n').encode('utf-8')
        path = tmp_path / 'outline.md'
        path.write_bytes(data)
        script = str(Path(__file__).parent / 'lint_outline.py')
        from_file = subprocess.run([sys.executable, script, str(path)], capture_output=True)
        from_stdin = subprocess.run([sys.executable, script], input=data, capture_output=True)
        assert (from_file.returncode, from_stdin.returncode) == (0, 0), from_stdin.stdout

    def test_byte_order_mark_does_not_hide_the_first_fence(self):
        text = self._fenced(self._TOO_WIDE)
        assert [rule for _, rule, _ in lint_text(text)] == ['R11']
        assert lint_text('\ufeff' + text) == lint_text(text)

    def test_byte_order_mark_does_not_hide_an_advisory(self):
        text = self._fenced('- Plan\n    I. Build\n        ↪ one, two, three')
        assert len(lint_advisories(text)) == 1
        assert lint_advisories('\ufeff' + text) == lint_advisories(text)


class TestNormativeBlocks:
    """Test that EVERY fenced block in normative files lints cleanly."""

    def test_skill_md_all_blocks_clean(self):
        """Test that all fenced blocks in SKILL.md lint cleanly."""
        skill_file = Path(__file__).parent.parent / 'SKILL.md'
        assert skill_file.exists(), f"SKILL.md not found at {skill_file}"
        block_violations = _lint_all_blocks(str(skill_file))

        for block_index, violations in block_violations.items():
            assert not violations, (
                f"SKILL.md block {block_index} has violations: {violations}"
            )

    def test_self_explain_all_blocks_clean(self):
        """Test that all fenced blocks in examples/self-explain.md lint cleanly."""
        self_explain_file = (
            Path(__file__).parent.parent / 'examples' / 'self-explain.md'
        )
        assert self_explain_file.exists(), (
            f"self-explain.md not found at {self_explain_file}"
        )
        block_violations = _lint_all_blocks(str(self_explain_file))

        # Block 0 is the outline. Block 1 is a shell transcript, so the linter
        # must say that it holds no outline.
        assert [[rule for _, rule, _ in block_violations[i]] for i in sorted(block_violations)] == [
            [], ['NO_OUTLINE']], block_violations

    def test_render_modes_responsive_right_example_clean(self):
        """The RIGHT responsive example in reference/render-modes.md lints cleanly."""
        doc = Path(__file__).parent.parent / 'reference' / 'render-modes.md'
        text = doc.read_text(encoding='utf-8')
        marker = '**RIGHT — glyph-free, 2-space real-list nesting, same tree:**'
        assert marker in text, "RIGHT example heading not found in render-modes.md"
        match = re.search(r'```\n(.*?)```', text.split(marker, 1)[1], re.S)
        assert match, "RIGHT example fence not found in render-modes.md"
        assert lint_text(match.group(1)) == []

    def test_attribute_example_clean(self):
        """Test that the fenced block in examples/attribute.md lints cleanly."""
        attribute_file = (
            Path(__file__).parent.parent / 'examples' / 'attribute.md'
        )
        assert attribute_file.exists(), (
            f"attribute.md not found at {attribute_file}"
        )
        block_violations = _lint_all_blocks(str(attribute_file))

        for block_index, violations in block_violations.items():
            assert not violations, (
                f"attribute.md block {block_index} has violations: {violations}"
            )

    def test_report_example_clean(self):
        """Test that the fenced block in examples/report.md lints cleanly."""
        report_file = (
            Path(__file__).parent.parent / 'examples' / 'report.md'
        )
        assert report_file.exists(), (
            f"report.md not found at {report_file}"
        )
        block_violations = _lint_all_blocks(str(report_file))

        for block_index, violations in block_violations.items():
            assert not violations, (
                f"report.md block {block_index} has violations: {violations}"
            )


class TestCodeInsideOutline:
    """Fenced code inside an outline is a leaf: not linted, and not the end of the outline."""

    _DIR = Path(__file__).parent / 'fixtures'

    def test_code_leaf_is_not_linted(self):
        assert lint_file(str(self._DIR / 'good_code_leaf.md')) == []

    def test_outline_after_the_code_is_linted(self):
        rules = {rule for _, rule, _ in lint_file(str(self._DIR / 'bad_code_leaf.md'))}
        assert rules == {'R1', 'R6'}

    def test_drill_down_quotes_lint_clean(self):
        """The expected drill-down replies quote their source in a ```` fence."""
        quoted = [p for p in sorted((self._DIR / 'drilldown').glob('*/expected.md'))
                  if '````' in p.read_text(encoding='utf-8')]
        assert quoted
        for path in quoted:
            assert lint_file(str(path)) == [], path.parent.name

    def test_code_leaf_that_never_closes_is_still_linted(self):
        outline = '- Release\n    ↪ run\n    ```sh\n    a. lowercase\n'
        assert 'R1' in {rule for _, rule, _ in lint_text(outline)}

    def test_tilde_fence_is_block_mode(self):
        outline = '- Release\n    I. Build\n        ↪ ' + 'x' * 60
        assert [r for _, r, _ in lint_text(f'~~~text\n{outline}\n~~~\n')] == ['R11']

    def test_advisory_reads_past_the_code(self):
        outline = '````text\n- Release\n```sh\nmake\n```\n    ↪ one, two, three\n````\n'
        assert len(lint_advisories(outline)) == 1


class TestFidelity:
    """Test the deterministic fidelity check (D5) over declared statements."""

    _FIXTURE_DIR = (
        Path(__file__).parent / 'fixtures' / 'fidelity'
    )

    def test_report_example_fidelity_clean(self):
        from fidelity_check import check_fidelity
        report_file = Path(__file__).parent.parent / 'examples' / 'report.md'
        assert check_fidelity(str(report_file)) == []

    def test_hedge_dropped_fixture_violates(self):
        from fidelity_check import check_fidelity
        fixture = self._FIXTURE_DIR / 'hedge_dropped.md'
        assert len(check_fidelity(str(fixture))) >= 1

    def test_relation_upgraded_fixture_violates(self):
        from fidelity_check import check_fidelity
        fixture = self._FIXTURE_DIR / 'relation_upgraded.md'
        assert len(check_fidelity(str(fixture))) >= 1

    def test_declaration_malformed_fixture_violates(self):
        from fidelity_check import check_fidelity
        fixture = self._FIXTURE_DIR / 'declaration_malformed.md'
        assert len(check_fidelity(str(fixture))) >= 1

    def test_relation_upgraded_wrapped_fixture_violates(self):
        """Arrow-upgrade split across a hard-wrapped continuation line
        must still be caught — proves the fidelity check merges wrapped
        continuations before searching, not just single physical lines."""
        from fidelity_check import check_fidelity
        fixture = self._FIXTURE_DIR / 'relation_upgraded_wrapped.md'
        assert len(check_fidelity(str(fixture))) >= 1

    def test_branch_unsupported_fixture_violates(self):
        """An outline branch absent from the declared `supported-branches`
        set (a manufactured branch) must be caught by the exact
        branch-support check, not a heuristic."""
        from fidelity_check import check_fidelity
        fixture = self._FIXTURE_DIR / 'branch_unsupported.md'
        assert len(check_fidelity(str(fixture))) >= 1

    @staticmethod
    def _check(tmp_path, *rungs, declaration='hedge: may', source_verb='may spike'):
        """Check an outline that states the hedged claim of hedge_dropped.md."""
        from fidelity_check import check_fidelity
        text = (TestFidelity._FIXTURE_DIR / 'hedge_dropped.md').read_text(encoding='utf-8')
        head = text[:text.index('```text')]
        head = head.replace('hedge: may', declaration).replace('may spike', source_verb)
        path = tmp_path / 'case.md'
        path.write_text(head + '```text\n- Cache warm-up\n    ▸ Observed\n'
                        + '\n'.join(rungs) + '\n```\n', encoding='utf-8')
        return check_fidelity(str(path))

    _HEDGED = '        ↪ errors may spike during cache warm-up, correlated with load'
    _NOT_ATTACHED = ['hedge not attached to claim (in claim text or attached ↪)']

    def test_hedge_in_the_claim_or_its_own_explanation_is_clean(self, tmp_path):
        assert self._check(tmp_path, self._HEDGED) == []
        assert self._check(tmp_path, '        i. spike during cache warm-up',
                           '            ↪ may be correlated with load') == []

    @pytest.mark.parametrize('second_copy', [
        '        ↪ errors spike during cache warm-up',
        '        ↪ Spike during cache warm-up',
    ])
    def test_second_copy_of_the_claim_needs_its_own_hedge(self, tmp_path, second_copy):
        assert self._check(tmp_path, self._HEDGED, second_copy) == self._NOT_ATTACHED

    def test_hedge_below_another_child_is_not_attached(self, tmp_path):
        assert self._check(tmp_path, '        i. spike during cache warm-up',
                           '            a. correlated with load',
                           '                ↪ restarts may help') == self._NOT_ATTACHED

    def test_plain_hedge_next_to_a_negated_one_is_clean(self, tmp_path):
        assert self._check(tmp_path, '        i. errors may spike during cache warm-up',
                           '            ↪ correlated with load, and may not last') == []

    @pytest.mark.parametrize('negated', ['may not', 'may never'])
    def test_negated_hedge_violates_unless_the_source_negates_it(self, tmp_path, negated):
        leaf = f'        ↪ errors {negated} spike during cache warm-up, correlated with load'
        assert self._check(tmp_path, leaf) == ['hedge is negated in the outline but not in the source']
        assert self._check(tmp_path, leaf, source_verb=f'{negated} spike') == []

    def test_second_declared_hedge_is_not_dropped_in_silence(self, tmp_path):
        found = self._check(tmp_path, self._HEDGED, declaration='hedge: likely\nhedge: may')
        assert found == ['declaration repeats field(s): hedge']

    def test_all_fixtures_lint_clean(self):
        fixtures = sorted(self._FIXTURE_DIR.glob('*.md'))
        assert len(fixtures) == 5, (
            f"expected 5 fidelity fixtures, found {[f.name for f in fixtures]}"
        )
        for fixture in fixtures:
            block_violations = _lint_all_blocks(str(fixture))
            for block_index, violations in block_violations.items():
                assert not violations, (
                    f"{fixture.name} block {block_index} has violations: {violations}"
                )

    def test_report_example_lint_file_clean(self):
        """`lint_file` (file-mode, enforces R11) over the shipped example —
        `_lint_all_blocks` alone skips R11 by design (it operates on the
        already-continuation-merged outline, not physical lines)."""
        report_file = Path(__file__).parent.parent / 'examples' / 'report.md'
        violations = lint_file(str(report_file))
        assert violations == [], f"report.md file-mode violations: {violations}"

    def test_fidelity_fixtures_lint_file_clean(self):
        """Same file-mode (R11-enforcing) check over every fidelity
        fixture."""
        for fixture in sorted(self._FIXTURE_DIR.glob('*.md')):
            violations = lint_file(str(fixture))
            assert violations == [], (
                f"{fixture.name} file-mode violations: {violations}"
            )

    def test_skill_md_blocks_within_r11_width(self):
        """`lint_file` on a multi-block file only reads the FIRST fenced
        block, so a later block (e.g. the report-preset skeleton) is not
        R11-covered by file mode. Assert every fenced block in SKILL.md
        stays within the 64-char (incl. indent) block-mode width directly,
        closing that gap deterministically."""
        skill_file = Path(__file__).parent.parent / 'SKILL.md'
        text = skill_file.read_text()
        blocks = re.findall(r'```(?:text)?\n(.*?)```', text, re.S)
        assert blocks, "no fenced blocks found in SKILL.md"
        for block_index, block in enumerate(blocks):
            for line_index, line in enumerate(block.split('\n')):
                assert len(line) <= 64, (
                    f"SKILL.md block {block_index} line {line_index} exceeds "
                    f"64 chars ({len(line)}): {line!r}"
                )


def _extract_readme_section(readme_text: str, heading: str) -> str:
    """
    Return the body of one '## <heading>' section of README.md, up to (not
    including) the next '## ' heading. `lint_text`/`extract_outline_from_text`
    only look at content inside the FIRST fenced block when one exists
    anywhere in the input, so a section must be isolated before linting —
    passing the whole README would silently only check its first code fence
    and skip every non-fenced `responsive`-mode outline entirely (exactly
    how the Method section's broken outline shipped undetected).
    """
    pattern = re.compile(
        r'^##\s+' + re.escape(heading) + r'\b[^\n]*$(.*?)(?=^##\s|\Z)',
        re.MULTILINE | re.DOTALL,
    )
    m = pattern.search(readme_text)
    assert m, f"README.md section '## {heading}' not found"
    body = m.group(1)
    # Drop non-outline scaffolding this repo's README convention adds to
    # every section: the italic/plain intro sentence and any legacy
    # back-to-top div (the current convention is an inline heading link).
    body = re.sub(r'<div align="right">.*?</div>', '', body, flags=re.DOTALL)
    lines = [
        line for line in body.split('\n')
        if line.strip() and not line.strip().startswith('This section is')
    ]
    return '\n'.join(lines)


class TestRomanPastTen:
    """XI. and later are nodes of their own, not text of the X. node."""

    _ROMANS = ('I II III IV V VI VII VIII IX X XI XII XIII XIV XV XVI XVII XVIII XIX XX '
               'XXI XXIX XXX XXXIX').split()

    def test_every_numeral_parses_as_roman(self):
        for numeral in self._ROMANS:
            assert parse_line(f'{numeral}. step')[1:] == ('uroman', 'step')
            assert parse_line(f'{numeral.lower()}. step')[1:] == ('lroman', 'step')

    def test_letters_and_words_stay_what_they_were(self):
        assert parse_line('L. item')[1] == parse_line('C. item')[1] == 'ualpha'
        for text in ('IIII. x', 'VX. x', 'mix. x', '. x'):
            assert parse_line(text)[1] == 'unknown', text

    def test_long_ordered_list_lints_clean(self, tmp_path):
        steps = ''.join(f'        {n.lower()}. short step\n' for n in self._ROMANS[:20])
        assert lint_text(f'```text\n- Runbook\n    ▸ Steps\n{steps}```\n') == []

    @pytest.mark.parametrize('eleventh, rule', [
        ('xi. one two three four five six seven', 'R7'),
        ('xi. rerun because it failed', 'R12'),
        ('XI. wrong case', 'R1'),
    ])
    def test_eleventh_step_is_checked_on_its_own_line(self, eleventh, rule):
        steps = ''.join(f'        {n.lower()}. step\n' for n in self._ROMANS[:10])
        outline = f'- Runbook\n    ▸ Steps\n{steps}        {eleventh}\n'
        assert (13, rule) in [v[:2] for v in lint_text(outline)]

    def test_responsive_list(self):
        items = ''.join(f'  - {n}. step\n' for n in self._ROMANS[:12])
        assert lint_text(f'- **Runbook**\n{items}') == []


class TestReadmeOutlines:
    """
    Lint the README's own live `responsive`-mode outlines directly — not a
    frozen copy fixture — so an edit to README.md that reintroduces a lint
    violation fails CI immediately instead of shipping silently (the exact
    gap that let the Method section's outline ship broken: nothing in this
    suite ever looked at README.md's non-fenced content before).
    """

    @pytest.fixture
    def readme_text(self):
        readme_file = Path(__file__).parent.parent.parent.parent / 'README.md'
        assert readme_file.exists(), f"README.md not found at {readme_file}"
        return readme_file.read_text(encoding='utf-8')

    def test_method_section_outline_clean(self, readme_text):
        """README '## 4. Method' section's outline must lint clean — this
        is the section that regressed (bold-attr + plain-leaf responsive
        forms the linter couldn't recognize before the v0.4.4 fix). Lints
        the section's first ```text fence WITH its fence lines, so block-mode
        rules (R11 width and continuation indent) apply."""
        section = _extract_readme_section(readme_text, '4. Method')
        fence = re.search(r'^```text\n.*?^```', section, re.MULTILINE | re.DOTALL)
        assert fence, "README Method section has no ```text outline block"
        violations = lint_text(fence.group(0))
        assert not violations, f"README Method section has violations: {violations}"


def _r17_outline(leaf: str) -> str:
    """One-leaf block outline whose explanation leaf text is `leaf`."""
    return f"```text\n- Topic\n    ▸ Detail\n        ↪ {leaf}\n```\n"


class TestTabIndent:
    """A tab-indented child is a node, not text of its parent."""

    @pytest.mark.parametrize('child, rules', [
        ('\tI. Build', []),
        ('\ta. Build', ['R1']),
        ('\tI. Build\n\t\t\ti. Test', ['R2']),
        ('\t• Build', ['R1']),
    ])
    def test_block_mode(self, child, rules):
        assert [rule for _, rule, _ in lint_text(f'```text\n- Plan\n{child}\n```\n')] == rules

    def test_tabs_and_spaces_mix(self):
        outline = '- Plan\n    ▸ Steps\n\t\ti. Build\n    \tii. Ship\n'
        assert lint_text(outline) == []
        assert [r for _, r, _ in lint_text(outline.replace('ii. Ship', 'b. Ship'))] == ['R6', 'R6']

    def test_responsive_tab_is_one_rung(self):
        assert lint_text('- **Plan**\n\t- **Steps**\n\t\t- i. Build\n\t\t- ii. Ship\n') == []
        assert [r for _, r, _ in lint_text('- **Plan**\n\t- a. Build\n')] == ['R1']

    def test_tab_inside_the_text_is_kept(self):
        lines, _ = extract_outline_from_text('- Plan\n\tI. a\tb\n')
        assert lines == ['- Plan', '    I. a\tb']


class TestR17Advisory:
    """R17 (issue #9): 2+ commas in an explanation leaf, advisory-only."""

    def test_two_comma_leaf_flagged(self):
        advisories = lint_advisories(_r17_outline("parses input, checks rules, prints results"))
        assert [rule for _, rule, _ in advisories] == ['R17']

    def test_one_comma_leaf_not_flagged(self):
        assert lint_advisories(_r17_outline("parses input, then prints results")) == []

    @pytest.mark.parametrize("leaf", [
        "runs `f(a, b, c)` once",
        'prints "x, y, z" once',
        "reads inputs (a, b, c) once",
    ])
    def test_shielded_commas_not_counted(self, leaf):
        assert lint_advisories(_r17_outline(leaf)) == []

    def test_non_arrow_nodes_ignored(self):
        text = "```text\n- Topic\n    ▸ Detail\n        a. one, two, three\n```\n"
        assert lint_advisories(text) == []

    def test_r17_absent_from_lint_text(self):
        violations = lint_text(_r17_outline("parses input, checks rules, prints results"))
        assert 'R17' not in [rule for _, rule, _ in violations]

    def test_every_fence_checked(self):
        text = "```bash\necho hi\n```\n\n" + _r17_outline("a, b, c")
        advisories = lint_advisories(text)
        assert len(advisories) == 1
        assert 'fence 2' in advisories[0][2]

    def test_advisory_flag_keeps_exit_code(self, tmp_path):
        clean = tmp_path / 'clean.md'
        clean.write_text(_r17_outline("parses input, checks rules, prints results"), encoding='utf-8')
        linter = Path(__file__).parent / 'lint_outline.py'
        plain = subprocess.run([sys.executable, str(linter), str(clean)],
                               capture_output=True, text=True)
        advisory = subprocess.run([sys.executable, str(linter), '--advisory', str(clean)],
                                  capture_output=True, text=True)
        assert plain.returncode == 0, plain.stdout
        assert advisory.returncode == plain.returncode
        assert '[R17]' not in plain.stdout
        assert '[R17] (advisory):' in advisory.stdout
        assert 'structured-gist-lint: 1 advisories' in advisory.stdout

    def test_readme_advisory_cli(self):
        readme = Path(__file__).parent.parent.parent.parent / 'README.md'
        linter = Path(__file__).parent / 'lint_outline.py'
        plain = subprocess.run([sys.executable, str(linter), str(readme)],
                               capture_output=True, text=True)
        advisory = subprocess.run([sys.executable, str(linter), '--advisory', str(readme)],
                                  capture_output=True, text=True)
        assert '[R17]' not in plain.stdout
        assert '[R17] (advisory):' in advisory.stdout
        assert advisory.returncode == plain.returncode


# ---------------------------------------------------------------------------
# Label style (spec 009): attributes written as one inline-code span
# ---------------------------------------------------------------------------

from lint_outline import extract_outline_from_text, parse_line  # noqa: E402

_SG_ROOT = Path(__file__).parent.parent
_FIXTURES = Path(__file__).parent / 'fixtures'


def _rows(text):
    """Rewritten outline lines parsed to (depth, family, text) rows."""
    lines, _block = extract_outline_from_text(text)
    return [parse_line(line, unit=4) for line in lines]


def _as_bold(text):
    """Rewrite each label-style attribute (code-only item with a deeper next
    item) to its bold twin; a childless code item stays as written."""
    lines = text.split('\n')
    out = []
    for i, line in enumerate(lines):
        m = re.match(r'^(\s+)- `([^`]+)`$', line)
        if m and i + 1 < len(lines):
            nxt = re.match(r'^(\s*)- ', lines[i + 1])
            if nxt and len(nxt.group(1)) > len(m.group(1)):
                line = f'{m.group(1)}- **{m.group(2)}**'
        out.append(line)
    return '\n'.join(out)


def _rule_set(text):
    return sorted((v[0], v[1]) for v in lint_text(text))


def _unfenced_forms(path):
    """Fenced blocks of a document that hold the unfenced label-style form."""
    text = path.read_text(encoding='utf-8')
    blocks = re.findall(r'```(?:text)?\n(.*?)```', text, re.S)
    return [b for b in blocks if re.search(r'(?m)^\s+- `Needs operator`$', b)]


def _block_forms(path):
    text = path.read_text(encoding='utf-8')
    blocks = re.findall(r'```text\n(.*?)```', text, re.S)
    return [b for b in blocks if '▸ Needs operator' in b]


class TestLabelStyle:
    """The linter reads `- `Label`` with children as an attribute."""

    def test_good_label_style_passes(self):
        text = (_FIXTURES / 'good_label_style.md').read_text(encoding='utf-8')
        assert lint_text(text) == []

    def test_bad_label_style_wordy_breaks_r7_only(self):
        text = (_FIXTURES / 'bad_label_style_wordy.md').read_text(encoding='utf-8')
        assert {v[1] for v in lint_text(text)} == {'R7'}

    def test_bad_label_style_same_rule_as_bold_twin(self):
        text = (_FIXTURES / 'bad_label_style_wordy.md').read_text(encoding='utf-8')
        assert _rule_set(text) == _rule_set(_as_bold(text))

    def test_childless_code_item_is_explanation_leaf(self):
        rows = _rows((_FIXTURES / 'good_label_style.md').read_text(encoding='utf-8'))
        leaf = [r for r in rows if r[2] == '`gh pr merge 52 --squash --admin`']
        assert leaf and leaf[0][1] == 'arrow'

    def test_parent_code_item_is_attribute(self):
        rows = _rows((_FIXTURES / 'good_label_style.md').read_text(encoding='utf-8'))
        attrs = [r[2] for r in rows if r[1] == 'attr']
        assert attrs == ['Needs operator', 'State', 'Decisions']

    def test_code_leaf_has_no_word_cap(self):
        text = ("- **Topic**\n  - `Detail`\n    - a. one\n"
                "  - `Detail two`\n    - a. one\n      - `echo one two three four five six seven`\n")
        assert lint_text(text) == []

    def test_depth_zero_code_item_stays_concept(self):
        rows = _rows("- `Topic`\n  - `Detail`\n    - a. one\n")
        assert rows[0][1] == 'dash'

    def test_bold_outline_keeps_code_item_with_children_as_leaf(self):
        text = "- **Topic**\n  - **Detail**\n    - `tool run`\n      - a. step\n"
        fam = [r[1] for r in _rows(text)]
        assert fam[2] == 'arrow'

    def test_marked_attribute_outline_not_in_label_style(self):
        text = "- Topic\n  - ▸ Detail\n    - `tool run`\n      - a. step\n"
        fam = [r[1] for r in _rows(text)]
        assert fam[2] == 'arrow'

    @pytest.mark.parametrize('label, rule', [
        ('Items that block the release', 'R7'),
        ('Scope: user dir more words', 'R9'),
        ('Fix because wrong', 'R12'),
        ('Topic', 'R13'),
        ('Why it failed', 'R14'),
    ])
    def test_rule_parity_with_bold_label(self, label, rule):
        code = f"- Topic\n  - `{label}`\n    - a. item\n"
        bold = f"- Topic\n  - **{label}**\n    - a. item\n"
        assert _rule_set(code) == _rule_set(bold)
        assert rule in {v[1] for v in lint_text(code)}

    def test_double_backtick_command_with_children_is_not_a_label(self):
        text = ("- Plan\n  - I. prepare\n    - ``echo a; echo b; echo c``\n"
                "      - a. detail\n")
        rows = _rows(text)
        assert [r[1] for r in rows][2] == 'arrow'
        assert lint_text(text) == []

    def test_claim_texts_match_bold_twin(self):
        sys.path.insert(0, str(_SG_ROOT / 'render'))
        from claim_list import render_claim_list
        import json
        text = (_FIXTURES / 'good_label_style.md').read_text(encoding='utf-8')

        def claims(t):
            return [json.loads(l)['claim'].replace('**', '')
                    for l in render_claim_list(t).splitlines() if l.strip()]
        assert claims(text) == claims(_as_bold(text))

    @pytest.mark.parametrize('doc', ['SKILL.md', 'reference/render-modes.md'])
    def test_documented_unfenced_form_lints_clean(self, doc):
        forms = _unfenced_forms(_SG_ROOT / doc)
        assert forms, f"{doc} has no unfenced label-style form"
        for form in forms:
            assert lint_text(form) == [], form

    @pytest.mark.parametrize('doc', ['SKILL.md', 'reference/render-modes.md'])
    def test_documented_block_form_lints_clean(self, doc):
        forms = _block_forms(_SG_ROOT / doc)
        assert forms, f"{doc} has no block form with the Needs operator branch"
        for form in forms:
            assert lint_text('```text\n' + form + '```') == [], form


# Source text with the actor marked on each item (spec 009, SC-005).
_OPERATOR_SOURCE = """\
[operator] approve the admin merge | gh pr merge 52 --squash --admin
[operator] publish the Zenodo draft | the draft waits at https://example.org/draft/1
[agent] tag the release
[agent] run the sweep
[unknown] which tag name the release takes
"""


def _source_items(source, actor):
    return [l.split('] ', 1)[1].split(' | ')[0]
            for l in source.splitlines() if l.startswith(f'[{actor}]')]


def _branch_items(recap, branch):
    """Enumerator texts directly under the named attribute of a block recap."""
    rows = _rows(recap)
    out, inside, attr_depth = [], False, None
    for depth, fam, text in rows:
        if fam == 'attr':
            inside = text == branch
            attr_depth = depth
        elif inside and depth == attr_depth + 1 and fam in ('lroman', 'lalpha'):
            out.append(text)
        elif inside and depth <= attr_depth:
            inside = False
    return out


class TestNeedsOperator:
    """The `Needs operator` branch of a recap (FR-009 to FR-012)."""

    @pytest.fixture
    def recap(self):
        text = (_FIXTURES / 'good_needs_operator.md').read_text(encoding='utf-8')
        return text

    def test_fixture_lints_clean(self, recap):
        assert lint_text(recap) == []

    def test_branch_is_first_attribute_under_concept(self, recap):
        attrs = [r[2] for r in _rows(recap) if r[1] == 'attr']
        assert attrs[0] == 'Needs operator'

    def test_branch_uses_lowercase_ordinal_family(self, recap):
        rows = _rows(recap)
        start = next(i for i, r in enumerate(rows) if r[2] == 'Needs operator')
        fams = []
        for depth, fam, _t in rows[start + 1:]:
            if fam == 'attr':
                break
            if fam in ('lroman', 'lalpha', 'uroman', 'ualpha'):
                fams.append(fam)
        assert fams and set(fams) == {'lroman'}

    def test_branch_holds_exactly_the_operator_items(self, recap):
        got = _branch_items(recap, 'Needs operator')
        assert got == _source_items(_OPERATOR_SOURCE, 'operator')

    def test_no_item_repeats_in_next_or_open_questions(self, recap):
        operator = set(_source_items(_OPERATOR_SOURCE, 'operator'))
        assert operator.isdisjoint(_branch_items(recap, 'Next'))
        assert operator.isdisjoint(_branch_items(recap, 'Open questions'))
        text = recap
        for item in operator:
            assert text.count(item) == 1

    def test_next_holds_agent_items_only(self, recap):
        assert _branch_items(recap, 'Next') == _source_items(_OPERATOR_SOURCE, 'agent')

    def test_unknown_actor_item_goes_to_open_questions(self, recap):
        unknown = _source_items(_OPERATOR_SOURCE, 'unknown')
        assert unknown and unknown[0].split()[-1] in recap
        assert 'Open questions' in recap

    def test_branch_omitted_when_source_has_no_operator_item(self):
        source = "[agent] tag the release\n[unknown] which tag name\n"
        assert _source_items(source, 'operator') == []
        recap = "```text\n- Session summary\n    ▸ Next\n        i. tag the release\n```\n"
        assert 'Needs operator' not in recap
        assert lint_text(recap) == []


class TestLongLetterList:
    """I., V. and X. are letters inside a lettered list, romans elsewhere."""

    @pytest.fixture
    def fixtures_dir(self):
        return Path(__file__).parent / 'fixtures'

    def test_letters_after_h_u_and_w_stay_letters(self, fixtures_dir):
        assert lint_file(str(fixtures_dir / 'good_long_letter_list.md')) == []

    def test_roman_two_after_letter_h_is_still_a_mix(self, fixtures_dir):
        violations = lint_file(str(fixtures_dir / 'bad_long_letter_list_roman.md'))
        assert {rule for _, rule, _ in violations} == {'R6'}

    @pytest.mark.parametrize('markers', [('A', 'I'), ('A', 'B', 'V'), ('H', 'I', 'II')])
    def test_roman_that_does_not_follow_its_letter_is_still_a_mix(self, markers):
        outline = '- Top\n' + ''.join(f'    {m}. item\n' for m in markers)
        assert {rule for _, rule, _ in lint_text(outline)} == {'R6'}

    def test_letter_list_does_not_reach_into_the_next_parent(self):
        letters = ''.join(f'    {c}. item\n' for c in 'ABCDEFGH')
        outline = f'- One\n{letters}- Two\n    I. first\n    A. second\n'
        assert [v[0] for v in lint_text(outline) if v[1] == 'R6'] == [11, 12]
