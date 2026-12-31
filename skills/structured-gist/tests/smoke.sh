#!/usr/bin/env bash
# Smoke tests for structured-gist skill — verifies structure, markers, examples, and wiring.
# Static tests only (no model invocation). Exit-code 0 on all pass, 1 on any fail.

set -uo pipefail

REPO_ROOT="$(git rev-parse --show-toplevel 2>/dev/null)"
[ -z "$REPO_ROOT" ] && { echo "FATAL: not in a git repo"; exit 2; }
cd "$REPO_ROOT" || exit 2

SKILL_DIR="skills/structured-gist"
PASS=0
FAIL=0

# Scratch space for checks that must not write tracked files or use process substitution.
smoke_tmp="$(mktemp -d "${TMPDIR:-/tmp}/smoke.XXXXXX")" || { echo "FATAL: mktemp failed"; exit 2; }
[ -n "$smoke_tmp" ] || { echo "FATAL: no temp dir"; exit 2; }
trap 'rm -rf "$smoke_tmp"' EXIT

assert() {
  local desc="$1" rc="$2"
  if [ "$rc" -eq 0 ]; then
    echo "PASS $desc"
    PASS=$((PASS + 1))
  else
    echo "FAIL $desc"
    FAIL=$((FAIL + 1))
  fi
}

# ---------------------------------------------------------------------------
# 1. SKILL.md exists
# ---------------------------------------------------------------------------
if [ -f "$SKILL_DIR/SKILL.md" ]; then
  assert "SKILL.md exists" 0
else
  assert "SKILL.md exists" 1
  echo "FATAL: $SKILL_DIR/SKILL.md not found; aborting"
  exit 2
fi

# ---------------------------------------------------------------------------
# 2. Frontmatter contains all four required keys: name, version, benchmark, description
# ---------------------------------------------------------------------------
FMatter="$SKILL_DIR/SKILL.md"
head_block=$(sed -n '/^---$/,/^---$/p' "$FMatter" | head -10)

has_name=$(echo "$head_block" | grep -c "^name:" || echo 0)
has_version=$(echo "$head_block" | grep -c "^version:" || echo 0)
has_benchmark=$(echo "$head_block" | grep -c "^benchmark:" || echo 0)
has_description=$(echo "$head_block" | grep -c "^description:" || echo 0)

[ "$has_name" -ge 1 ] && assert "frontmatter has name:" 0 || assert "frontmatter has name:" 1
[ "$has_version" -ge 1 ] && assert "frontmatter has version:" 0 || assert "frontmatter has version:" 1
[ "$has_benchmark" -ge 1 ] && assert "frontmatter has benchmark:" 0 || assert "frontmatter has benchmark:" 1
[ "$has_description" -ge 1 ] && assert "frontmatter has description:" 0 || assert "frontmatter has description:" 1

# ---------------------------------------------------------------------------
# 3. Frontmatter name: value is exactly "structured-gist"
# ---------------------------------------------------------------------------
name_value=$(grep "^name:" "$FMatter" | head -1 | sed 's/^name: *//;s/"//g' | xargs)
if [ "$name_value" = "structured-gist" ]; then
  assert "name: is exactly structured-gist" 0
else
  assert "name: is exactly structured-gist" 1
  echo " got: '$name_value'"
fi

# ---------------------------------------------------------------------------
# 4. SKILL.md contains all required section headings
# ---------------------------------------------------------------------------
sections=("## Activation" "## Granularity" "## Marker taxonomy" "## Length gradient" "## Emphasis taxonomy" "## Leaf preservation" "## Carve-outs")
for section in "${sections[@]}"; do
  if grep -q "^${section}$" "$FMatter"; then
    assert "section present: $section" 0
  else
    assert "section present: $section" 1
  fi
done

# ---------------------------------------------------------------------------
# 5. Marker taxonomy references literal glyphs: I. II., A. B., i. ii., ↪, ▸
# ---------------------------------------------------------------------------
has_roman=$(grep -q "I\. II\." "$FMatter" && echo 1 || echo 0)
has_alpha=$(grep -q "A\. B\." "$FMatter" && echo 1 || echo 0)
has_lowercase=$(grep -q "i\. ii\." "$FMatter" && echo 1 || echo 0)
has_arrow=$(grep -q "↪" "$FMatter" && echo 1 || echo 0)
has_attr=$(grep -q "▸" "$FMatter" && echo 1 || echo 0)

[ "$has_roman" -eq 1 ] && assert "marker glyph I. II. present" 0 || assert "marker glyph I. II. present" 1
[ "$has_alpha" -eq 1 ] && assert "marker glyph A. B. present" 0 || assert "marker glyph A. B. present" 1
[ "$has_lowercase" -eq 1 ] && assert "marker glyph i. ii. present" 0 || assert "marker glyph i. ii. present" 1
[ "$has_arrow" -eq 1 ] && assert "marker glyph ↪ present" 0 || assert "marker glyph ↪ present" 1
[ "$has_attr" -eq 1 ] && assert "marker glyph ▸ present" 0 || assert "marker glyph ▸ present" 1

# ---------------------------------------------------------------------------
# 6. Benchmark file exists and contains "fact_retention_delta"
# ---------------------------------------------------------------------------
bench_file="$SKILL_DIR/tests/benchmark.md"
if [ -f "$bench_file" ]; then
  assert "benchmark.md exists" 0
  if grep -q "fact_retention_delta" "$bench_file"; then
    assert "benchmark references fact_retention_delta" 0
  else
    assert "benchmark references fact_retention_delta" 1
  fi
else
  assert "benchmark.md exists" 1
fi

# ---------------------------------------------------------------------------
# 7. Example file exists: standard.md (archived files in docs/archive/granularity/)
# ---------------------------------------------------------------------------
if [ -f "$SKILL_DIR/examples/standard.md" ]; then
  assert "examples/standard.md exists" 0
else
  assert "examples/standard.md exists" 1
fi

# Check that archived granularity examples exist
if [ -f "docs/archive/granularity/skim.md" ]; then
  assert "docs/archive/granularity/skim.md exists" 0
else
  assert "docs/archive/granularity/skim.md exists" 1
fi

if [ -f "docs/archive/granularity/deep.md" ]; then
  assert "docs/archive/granularity/deep.md exists" 0
else
  assert "docs/archive/granularity/deep.md exists" 1
fi

# ---------------------------------------------------------------------------
# 8. MANIFEST.md references structured-gist (DomI-only check; conditional —
# public repo carries no MANIFEST.md, skip there)
# ---------------------------------------------------------------------------
if [ -f "MANIFEST.md" ]; then
  if grep -q "### structured-gist" MANIFEST.md; then
    assert "MANIFEST.md references structured-gist" 0
  else
    assert "MANIFEST.md references structured-gist" 1
  fi
else
  echo "SKIP MANIFEST.md references structured-gist (no MANIFEST.md — not a DomI checkout)"
fi

# ---------------------------------------------------------------------------
# 11. SKILL.md contains "## Caveman coexistence" section
# ---------------------------------------------------------------------------
if grep -q "^## Caveman coexistence$" "$FMatter"; then
  assert "section present: ## Caveman coexistence" 0
else
  assert "section present: ## Caveman coexistence" 1
fi

# Independence guard: SKILL.md must state structured-gist never invokes/activates caveman
if grep -qi "NEVER invokes, activates, or implies caveman" "$FMatter"; then
  assert "independence-from-caveman stated" 0
else
  assert "independence-from-caveman stated" 1
fi

# ---------------------------------------------------------------------------
# 12. SKILL.md contains "wenyan-ultra"
# ---------------------------------------------------------------------------
if grep -q "wenyan-ultra" "$FMatter"; then
  assert "SKILL.md contains wenyan-ultra" 0
else
  assert "SKILL.md contains wenyan-ultra" 1
fi

# ---------------------------------------------------------------------------
# 13. SKILL.md contains "Latin even under wenyan"
# ---------------------------------------------------------------------------
if grep -q "Latin even under wenyan" "$FMatter"; then
  assert "SKILL.md contains Latin even under wenyan" 0
else
  assert "SKILL.md contains Latin even under wenyan" 1
fi

# ---------------------------------------------------------------------------
# 14. SKILL.md contains all six caveman mode names
# ---------------------------------------------------------------------------
caveman_modes=("lite" "full" "ultra" "wenyan-lite" "wenyan-full" "wenyan-ultra")
for mode in "${caveman_modes[@]}"; do
  if grep -q "$mode" "$FMatter"; then
    assert "SKILL.md contains caveman mode: $mode" 0
  else
    assert "SKILL.md contains caveman mode: $mode" 1
  fi
done

# ---------------------------------------------------------------------------
# 15. Example file caveman-combo.md exists
# ---------------------------------------------------------------------------
if [ -f "$SKILL_DIR/examples/caveman-combo.md" ]; then
  assert "examples/caveman-combo.md exists" 0
else
  assert "examples/caveman-combo.md exists" 1
fi

# ---------------------------------------------------------------------------
# 16. Linter tests: good_attribute.md lints clean
# ---------------------------------------------------------------------------
fixture_file="$SKILL_DIR/tests/fixtures/good_attribute.md"
if [ -f "$fixture_file" ]; then
  python3 "$SKILL_DIR/tests/lint_outline.py" "$fixture_file" > /dev/null 2>&1
  rc=$?
  [ "$rc" -eq 0 ] && assert "good_attribute.md lints clean (exit 0)" 0 || assert "good_attribute.md lints clean (exit 0)" 1
else
  assert "good_attribute.md exists" 1
fi

# ---------------------------------------------------------------------------
# 17. Linter tests: good_nonleaf_arrow.md lints clean
# ---------------------------------------------------------------------------
fixture_file="$SKILL_DIR/tests/fixtures/good_nonleaf_arrow.md"
if [ -f "$fixture_file" ]; then
  python3 "$SKILL_DIR/tests/lint_outline.py" "$fixture_file" > /dev/null 2>&1
  rc=$?
  [ "$rc" -eq 0 ] && assert "good_nonleaf_arrow.md lints clean (exit 0)" 0 || assert "good_nonleaf_arrow.md lints clean (exit 0)" 1
else
  assert "good_nonleaf_arrow.md exists" 1
fi

# ---------------------------------------------------------------------------
# 18. Linter tests: bad_attr_self_nest.md fails with R8
# ---------------------------------------------------------------------------
fixture_file="$SKILL_DIR/tests/fixtures/bad_attr_self_nest.md"
if [ -f "$fixture_file" ]; then
  output=$(python3 "$SKILL_DIR/tests/lint_outline.py" "$fixture_file" 2>&1) && rc=0 || rc=$?
  has_r8=$(grep -q "\[R8\]" <<< "$output" && echo 1 || echo 0)
  [ "$rc" -eq 1 ] && [ "$has_r8" -eq 1 ] && assert "bad_attr_self_nest.md fails with R8" 0 || assert "bad_attr_self_nest.md fails with R8" 1
else
  assert "bad_attr_self_nest.md exists" 1
fi

# ---------------------------------------------------------------------------
# 19. Linter tests: bad_nonleaf_arrow_not_first.md fails with R4
# ---------------------------------------------------------------------------
fixture_file="$SKILL_DIR/tests/fixtures/bad_nonleaf_arrow_not_first.md"
if [ -f "$fixture_file" ]; then
  output=$(python3 "$SKILL_DIR/tests/lint_outline.py" "$fixture_file" 2>&1) && rc=0 || rc=$?
  has_r4=$(grep -q "\[R4\]" <<< "$output" && echo 1 || echo 0)
  [ "$rc" -eq 1 ] && [ "$has_r4" -eq 1 ] && assert "bad_nonleaf_arrow_not_first.md fails with R4" 0 || assert "bad_nonleaf_arrow_not_first.md fails with R4" 1
else
  assert "bad_nonleaf_arrow_not_first.md exists" 1
fi

# ---------------------------------------------------------------------------
# 20. Linter tests: bad_r9.md fails with R9
# ---------------------------------------------------------------------------
fixture_file="$SKILL_DIR/tests/fixtures/bad_r9.md"
if [ -f "$fixture_file" ]; then
  output=$(python3 "$SKILL_DIR/tests/lint_outline.py" "$fixture_file" 2>&1) && rc=0 || rc=$?
  has_r9=$(grep -q "\[R9\]" <<< "$output" && echo 1 || echo 0)
  [ "$rc" -eq 1 ] && [ "$has_r9" -eq 1 ] && assert "bad_r9.md fails with R9" 0 || assert "bad_r9.md fails with R9" 1
else
  assert "bad_r9.md exists" 1
fi

# ---------------------------------------------------------------------------
# 21. Linter tests: good_r9.md lints clean
# ---------------------------------------------------------------------------
fixture_file="$SKILL_DIR/tests/fixtures/good_r9.md"
if [ -f "$fixture_file" ]; then
  python3 "$SKILL_DIR/tests/lint_outline.py" "$fixture_file" > /dev/null 2>&1 && rc=0 || rc=$?
  [ "$rc" -eq 0 ] && assert "good_r9.md lints clean (exit 0)" 0 || assert "good_r9.md lints clean (exit 0)" 1
else
  assert "good_r9.md exists" 1
fi

# ---------------------------------------------------------------------------
# 22. Linter tests: good_r11.md lints clean
# ---------------------------------------------------------------------------
fixture_file="$SKILL_DIR/tests/fixtures/good_r11.md"
if [ -f "$fixture_file" ]; then
  python3 "$SKILL_DIR/tests/lint_outline.py" "$fixture_file" > /dev/null 2>&1 && rc=0 || rc=$?
  [ "$rc" -eq 0 ] && assert "good_r11.md lints clean (exit 0)" 0 || assert "good_r11.md lints clean (exit 0)" 1
else
  assert "good_r11.md exists" 1
fi

# ---------------------------------------------------------------------------
# 23. Linter tests: bad_r11_long.md fails with R11
# ---------------------------------------------------------------------------
fixture_file="$SKILL_DIR/tests/fixtures/bad_r11_long.md"
if [ -f "$fixture_file" ]; then
  output=$(python3 "$SKILL_DIR/tests/lint_outline.py" "$fixture_file" 2>&1) && rc=0 || rc=$?
  has_r11=$(grep -q "\[R11\]" <<< "$output" && echo 1 || echo 0)
  [ "$rc" -eq 1 ] && [ "$has_r11" -eq 1 ] && assert "bad_r11_long.md fails with R11" 0 || assert "bad_r11_long.md fails with R11" 1
else
  assert "bad_r11_long.md exists" 1
fi

# ---------------------------------------------------------------------------
# 24. Linter tests: bad_r11_indent.md fails with R11
# ---------------------------------------------------------------------------
fixture_file="$SKILL_DIR/tests/fixtures/bad_r11_indent.md"
if [ -f "$fixture_file" ]; then
  output=$(python3 "$SKILL_DIR/tests/lint_outline.py" "$fixture_file" 2>&1) && rc=0 || rc=$?
  has_r11=$(grep -q "\[R11\]" <<< "$output" && echo 1 || echo 0)
  [ "$rc" -eq 1 ] && [ "$has_r11" -eq 1 ] && assert "bad_r11_indent.md fails with R11" 0 || assert "bad_r11_indent.md fails with R11" 1
else
  assert "bad_r11_indent.md exists" 1
fi

# ---------------------------------------------------------------------------
# 24b. Linter tests: good_r11_width120.md fails at default, passes at width 120
# ---------------------------------------------------------------------------
fixture_file="$SKILL_DIR/tests/fixtures/good_r11_width120.md"
if [ -f "$fixture_file" ]; then
  # Should fail at default width (64)
  output=$(env -u STRUCTURED_GIST_WIDTH python3 "$SKILL_DIR/tests/lint_outline.py" "$fixture_file" 2>&1) && rc=0 || rc=$?
  has_r11=$(grep -q "\[R11\]" <<< "$output" && echo 1 || echo 0)
  [ "$rc" -eq 1 ] && [ "$has_r11" -eq 1 ] && assert "good_r11_width120.md fails at default width" 0 || assert "good_r11_width120.md fails at default width" 1

  # Should pass at width 120
  python3 "$SKILL_DIR/tests/lint_outline.py" --width 120 "$fixture_file" > /dev/null 2>&1 && rc=0 || rc=$?
  [ "$rc" -eq 0 ] && assert "good_r11_width120.md passes at --width 120" 0 || assert "good_r11_width120.md passes at --width 120" 1

  # Longest line is 95 code points: COLUMNS=172 auto gives 120 (pass), COLUMNS=100 auto gives 92 (fail)
  COLUMNS=172 python3 "$SKILL_DIR/tests/lint_outline.py" --width auto "$fixture_file" > /dev/null 2>&1 && rc=0 || rc=$?
  [ "$rc" -eq 0 ] && assert "good_r11_width120.md passes at --width auto with COLUMNS=172" 0 || assert "good_r11_width120.md passes at --width auto with COLUMNS=172" 1
  output=$(COLUMNS=100 python3 "$SKILL_DIR/tests/lint_outline.py" --width auto "$fixture_file" 2>&1) && rc=0 || rc=$?
  has_r11=$(grep -q "\[R11\]" <<< "$output" && echo 1 || echo 0)
  [ "$rc" -eq 1 ] && [ "$has_r11" -eq 1 ] && assert "good_r11_width120.md fails at --width auto with COLUMNS=100" 0 || assert "good_r11_width120.md fails at --width auto with COLUMNS=100" 1
else
  assert "good_r11_width120.md exists" 1
fi

# ---------------------------------------------------------------------------
# 25. Linter tests: good_responsive.md lints clean
# ---------------------------------------------------------------------------
fixture_file="$SKILL_DIR/tests/fixtures/good_responsive.md"
if [ -f "$fixture_file" ]; then
  python3 "$SKILL_DIR/tests/lint_outline.py" "$fixture_file" > /dev/null 2>&1 && rc=0 || rc=$?
  [ "$rc" -eq 0 ] && assert "good_responsive.md lints clean (exit 0)" 0 || assert "good_responsive.md lints clean (exit 0)" 1
else
  assert "good_responsive.md exists" 1
fi

# ---------------------------------------------------------------------------
# 26. Linter tests: bad_responsive_ladder.md fails with R8
# ---------------------------------------------------------------------------
fixture_file="$SKILL_DIR/tests/fixtures/bad_responsive_ladder.md"
if [ -f "$fixture_file" ]; then
  output=$(python3 "$SKILL_DIR/tests/lint_outline.py" "$fixture_file" 2>&1) && rc=0 || rc=$?
  has_r8=$(grep -q "\[R8\]" <<< "$output" && echo 1 || echo 0)
  [ "$rc" -eq 1 ] && [ "$has_r8" -eq 1 ] && assert "bad_responsive_ladder.md fails with R8" 0 || assert "bad_responsive_ladder.md fails with R8" 1
else
  assert "bad_responsive_ladder.md exists" 1
fi

# ---------------------------------------------------------------------------
# 27. Linter tests: good_responsive_glyphfree.md lints clean (bold-attr fix)
# ---------------------------------------------------------------------------
fixture_file="$SKILL_DIR/tests/fixtures/good_responsive_glyphfree.md"
if [ -f "$fixture_file" ]; then
  python3 "$SKILL_DIR/tests/lint_outline.py" "$fixture_file" > /dev/null 2>&1 && rc=0 || rc=$?
  [ "$rc" -eq 0 ] && assert "good_responsive_glyphfree.md lints clean (exit 0)" 0 || assert "good_responsive_glyphfree.md lints clean (exit 0)" 1
else
  assert "good_responsive_glyphfree.md exists" 1
fi

# ---------------------------------------------------------------------------
# 28. Linter tests: good_responsive_explanation_leaf.md lints clean
# ---------------------------------------------------------------------------
fixture_file="$SKILL_DIR/tests/fixtures/good_responsive_explanation_leaf.md"
if [ -f "$fixture_file" ]; then
  python3 "$SKILL_DIR/tests/lint_outline.py" "$fixture_file" > /dev/null 2>&1 && rc=0 || rc=$?
  [ "$rc" -eq 0 ] && assert "good_responsive_explanation_leaf.md lints clean (exit 0)" 0 || assert "good_responsive_explanation_leaf.md lints clean (exit 0)" 1
else
  assert "good_responsive_explanation_leaf.md exists" 1
fi

# ---------------------------------------------------------------------------
# 29. Linter tests: good_responsive_role_ladder.md lints clean (regression)
# ---------------------------------------------------------------------------
fixture_file="$SKILL_DIR/tests/fixtures/good_responsive_role_ladder.md"
if [ -f "$fixture_file" ]; then
  python3 "$SKILL_DIR/tests/lint_outline.py" "$fixture_file" > /dev/null 2>&1 && rc=0 || rc=$?
  [ "$rc" -eq 0 ] && assert "good_responsive_role_ladder.md lints clean (exit 0)" 0 || assert "good_responsive_role_ladder.md lints clean (exit 0)" 1
else
  assert "good_responsive_role_ladder.md exists" 1
fi

# ---------------------------------------------------------------------------
# 30. Linter tests: bad_responsive_unbolded_attr.md fails
# ---------------------------------------------------------------------------
fixture_file="$SKILL_DIR/tests/fixtures/bad_responsive_unbolded_attr.md"
if [ -f "$fixture_file" ]; then
  python3 "$SKILL_DIR/tests/lint_outline.py" "$fixture_file" > /dev/null 2>&1 && rc=0 || rc=$?
  [ "$rc" -eq 1 ] && assert "bad_responsive_unbolded_attr.md fails" 0 || assert "bad_responsive_unbolded_attr.md fails" 1
else
  assert "bad_responsive_unbolded_attr.md exists" 1
fi

# ---------------------------------------------------------------------------
# 31. Linter tests: bad_r9_arrow_splice.md fails with R9 (chained mid-line →)
# ---------------------------------------------------------------------------
fixture_file="$SKILL_DIR/tests/fixtures/bad_r9_arrow_splice.md"
if [ -f "$fixture_file" ]; then
  output=$(python3 "$SKILL_DIR/tests/lint_outline.py" "$fixture_file" 2>&1) && rc=0 || rc=$?
  has_r9=$(grep -q "\[R9\]" <<< "$output" && echo 1 || echo 0)
  [ "$rc" -eq 1 ] && [ "$has_r9" -eq 1 ] && assert "bad_r9_arrow_splice.md fails with R9" 0 || assert "bad_r9_arrow_splice.md fails with R9" 1
else
  assert "bad_r9_arrow_splice.md exists" 1
fi

# ---------------------------------------------------------------------------
# 32. Linter tests: bad_r10_arrow_multi.md fails with R9 (';'-joined chain)
# ---------------------------------------------------------------------------
fixture_file="$SKILL_DIR/tests/fixtures/bad_r10_arrow_multi.md"
if [ -f "$fixture_file" ]; then
  output=$(python3 "$SKILL_DIR/tests/lint_outline.py" "$fixture_file" 2>&1) && rc=0 || rc=$?
  has_r9=$(grep -q "\[R9\]" <<< "$output" && echo 1 || echo 0)
  [ "$rc" -eq 1 ] && [ "$has_r9" -eq 1 ] && assert "bad_r10_arrow_multi.md fails with R9" 0 || assert "bad_r10_arrow_multi.md fails with R9" 1
else
  assert "bad_r10_arrow_multi.md exists" 1
fi

# ---------------------------------------------------------------------------
# 33. Linter tests: good_arrow_branch_preview.md lints clean (R5 ratio fix)
# ---------------------------------------------------------------------------
fixture_file="$SKILL_DIR/tests/fixtures/good_arrow_branch_preview.md"
if [ -f "$fixture_file" ]; then
  python3 "$SKILL_DIR/tests/lint_outline.py" "$fixture_file" > /dev/null 2>&1 && rc=0 || rc=$?
  [ "$rc" -eq 0 ] && assert "good_arrow_branch_preview.md lints clean (exit 0)" 0 || assert "good_arrow_branch_preview.md lints clean (exit 0)" 1
else
  assert "good_arrow_branch_preview.md exists" 1
fi

# ---------------------------------------------------------------------------
# 34. Linter tests: good_r5_deep_arrows.md lints clean (R5 ratio fix)
# ---------------------------------------------------------------------------
fixture_file="$SKILL_DIR/tests/fixtures/good_r5_deep_arrows.md"
if [ -f "$fixture_file" ]; then
  python3 "$SKILL_DIR/tests/lint_outline.py" "$fixture_file" > /dev/null 2>&1 && rc=0 || rc=$?
  [ "$rc" -eq 0 ] && assert "good_r5_deep_arrows.md lints clean (exit 0)" 0 || assert "good_r5_deep_arrows.md lints clean (exit 0)" 1
else
  assert "good_r5_deep_arrows.md exists" 1
fi

# ---------------------------------------------------------------------------
# 35. Linter tests: good_r2_no_skip.md lints clean (R2 coverage)
# ---------------------------------------------------------------------------
fixture_file="$SKILL_DIR/tests/fixtures/good_r2_no_skip.md"
if [ -f "$fixture_file" ]; then
  python3 "$SKILL_DIR/tests/lint_outline.py" "$fixture_file" > /dev/null 2>&1 && rc=0 || rc=$?
  [ "$rc" -eq 0 ] && assert "good_r2_no_skip.md lints clean (exit 0)" 0 || assert "good_r2_no_skip.md lints clean (exit 0)" 1
else
  assert "good_r2_no_skip.md exists" 1
fi

# ---------------------------------------------------------------------------
# 36. Linter tests: bad_r2_skip_rung.md fails with R2
# ---------------------------------------------------------------------------
fixture_file="$SKILL_DIR/tests/fixtures/bad_r2_skip_rung.md"
if [ -f "$fixture_file" ]; then
  output=$(python3 "$SKILL_DIR/tests/lint_outline.py" "$fixture_file" 2>&1) && rc=0 || rc=$?
  has_r2=$(grep -q "\[R2\]" <<< "$output" && echo 1 || echo 0)
  [ "$rc" -eq 1 ] && [ "$has_r2" -eq 1 ] && assert "bad_r2_skip_rung.md fails with R2" 0 || assert "bad_r2_skip_rung.md fails with R2" 1
else
  assert "bad_r2_skip_rung.md exists" 1
fi

# ---------------------------------------------------------------------------
# T007: Assert no file contains "STATUS: pending-review" (search text, not secret)
# ---------------------------------------------------------------------------
grep_result=$(grep -r "STATUS: pending-review" "$REPO_ROOT" \
  --exclude-dir=.git \
  --exclude="smoke.sh" \
  --exclude="tasks.md" \
  --exclude="requirements.md" \
  2>/dev/null | wc -l)
if [ "$grep_result" -eq 0 ]; then
  assert "no file contains STATUS: pending-review" 0
else
  assert "no file contains STATUS: pending-review" 1
  echo " found $grep_result match(es)"
fi

# ---------------------------------------------------------------------------
# 37. Linter tests: bad_r16_depth_indent.md fails with R16
# ---------------------------------------------------------------------------
fixture_file="$SKILL_DIR/tests/fixtures/bad_r16_depth_indent.md"
if [ -f "$fixture_file" ]; then
  output=$(python3 "$SKILL_DIR/tests/lint_outline.py" "$fixture_file" 2>&1) && rc=0 || rc=$?
  has_r16=$(grep -q "\[R16\]" <<< "$output" && echo 1 || echo 0)
  [ "$rc" -eq 1 ] && [ "$has_r16" -eq 1 ] && assert "bad_r16_depth_indent.md fails with R16" 0 || assert "bad_r16_depth_indent.md fails with R16" 1
else
  assert "bad_r16_depth_indent.md exists" 1
fi

# ---------------------------------------------------------------------------
# 38. Linter tests: bad_r16_depth_indent_arrow.md fails with R16
# ---------------------------------------------------------------------------
fixture_file="$SKILL_DIR/tests/fixtures/bad_r16_depth_indent_arrow.md"
if [ -f "$fixture_file" ]; then
  output=$(python3 "$SKILL_DIR/tests/lint_outline.py" "$fixture_file" 2>&1) && rc=0 || rc=$?
  has_r16=$(grep -q "\[R16\]" <<< "$output" && echo 1 || echo 0)
  [ "$rc" -eq 1 ] && [ "$has_r16" -eq 1 ] && assert "bad_r16_depth_indent_arrow.md fails with R16" 0 || assert "bad_r16_depth_indent_arrow.md fails with R16" 1
else
  assert "bad_r16_depth_indent_arrow.md exists" 1
fi

# ---------------------------------------------------------------------------
# 39. Linter tests: good_r16_depth_indent.md lints clean
# ---------------------------------------------------------------------------
fixture_file="$SKILL_DIR/tests/fixtures/good_r16_depth_indent.md"
if [ -f "$fixture_file" ]; then
  python3 "$SKILL_DIR/tests/lint_outline.py" "$fixture_file" > /dev/null 2>&1 && rc=0 || rc=$?
  [ "$rc" -eq 0 ] && assert "good_r16_depth_indent.md lints clean (exit 0)" 0 || assert "good_r16_depth_indent.md lints clean (exit 0)" 1
else
  assert "good_r16_depth_indent.md exists" 1
fi

# ---------------------------------------------------------------------------
# 40. T032: Double-run determinism check (guarded, placeholder assertion)
# run_deterministic.sh should exist and be runnable; when it is, a future
# test will verify that two runs produce byte-identical results/deterministic.json.
# For now, this is a placeholder: if the file exists, verify it's executable;
# if not, skip with a clear "not yet implemented" message.
# ---------------------------------------------------------------------------
SC_DETERMINISTIC="skills/structured-gist/benchmarks/semantic-compression/run_deterministic.sh"
if [ -f "$SC_DETERMINISTIC" ]; then
  if [ -x "$SC_DETERMINISTIC" ]; then
    assert "run_deterministic.sh is executable" 0
  else
    assert "run_deterministic.sh is executable" 1
    echo " (note: marking FAIL; script should have +x permission)"
  fi
else
  # Not yet implemented — skip gracefully
  echo "SKIP run_deterministic.sh double-run (not yet implemented; file does not exist)"
fi

# ---------------------------------------------------------------------------
# 41. T040a: Workflow files must NOT contain "run_judged.sh"
# This structurally proves the judged lane is excluded from CI.
# ---------------------------------------------------------------------------
workflow_dir=".github/workflows"
if [ -d "$workflow_dir" ]; then
  judged_in_workflows=$(grep -r "run_judged.sh" "$workflow_dir" 2>/dev/null | wc -l)
  if [ "$judged_in_workflows" -eq 0 ]; then
    assert "no workflow files contain run_judged.sh" 0
  else
    assert "no workflow files contain run_judged.sh" 1
    echo " found $judged_in_workflows match(es)"
  fi
else
  # Workflows directory doesn't exist yet — skip
  echo "SKIP workflow run_judged.sh check (workflows directory does not exist)"
fi

# ---------------------------------------------------------------------------
# 42. Semantic-compression gold.json files: valid JSON
# ---------------------------------------------------------------------------
benchmark_dir="$SKILL_DIR/benchmarks/semantic-compression"
if [ -d "$benchmark_dir" ]; then
  for gold_file in $(find "$benchmark_dir" -path "*/regression/*/gold.json" -o -path "*/pressure-tests/*/gold.json" | grep -v registrar-hedge); do
    # Verify valid JSON
    if python3 -c "import json; json.load(open('$gold_file'))" 2>/dev/null; then
      assert "gold.json valid JSON: $(basename $(dirname $gold_file))" 0
    else
      assert "gold.json valid JSON: $(basename $(dirname $gold_file))" 1
    fi
  done
else
  echo "SKIP gold.json JSON validation (benchmark directory does not exist)"
fi

# ---------------------------------------------------------------------------
# 43. Semantic-compression gold.json: attaches_to references are valid
# ---------------------------------------------------------------------------
if [ -d "$benchmark_dir" ]; then
  for gold_file in $(find "$benchmark_dir" -path "*/regression/*/gold.json" -o -path "*/pressure-tests/*/gold.json" | grep -v registrar-hedge); do
    # Extract all fact IDs and all attaches_to references, verify no dangling refs
    fact_ids=$(python3 -c "
import json
try:
  with open('$gold_file') as f:
    data = json.load(f)
    for fact in data.get('facts', []):
      if 'id' in fact:
        print(fact['id'])
except:
  pass
" 2>/dev/null | sort)

    dangling=$(python3 -c "
import json
try:
  with open('$gold_file') as f:
    data = json.load(f)
    fact_ids = set(fact.get('id') for fact in data.get('facts', []) if fact.get('id'))
    for fact in data.get('facts', []):
      if 'attaches_to' in fact:
        target = fact.get('attaches_to')
        if target not in fact_ids:
          print(f\"{fact.get('id')}: attaches_to '{target}' does not exist\")
except:
  pass
" 2>/dev/null)

    if [ -z "$dangling" ]; then
      assert "gold.json attaches_to refs valid: $(basename $(dirname $gold_file))" 0
    else
      assert "gold.json attaches_to refs valid: $(basename $(dirname $gold_file))" 1
      echo " $dangling"
    fi
  done
else
  echo "SKIP gold.json attaches_to validation (benchmark directory does not exist)"
fi

# ---------------------------------------------------------------------------
# 44. T055: Claim-list fixture sweep (SC-005)
# Render all fixtures through claim_list.py and verify zero schema validation failures
# ---------------------------------------------------------------------------
if python3 -c "
import json, sys
from pathlib import Path
sys.path.insert(0, 'skills/structured-gist/tests')
sys.path.insert(0, 'skills/structured-gist/render')
from claim_list import render_claim_list, _validate_record

fixtures_dir = Path('skills/structured-gist/tests/fixtures')
fixture_files = sorted(fixtures_dir.glob('*.md'))
total_records = 0
validation_failures = 0

for fixture_file in fixture_files:
    with open(fixture_file) as f:
        text = f.read()
    try:
        jsonl = render_claim_list(text)
        lines = [line.strip() for line in jsonl.strip().split('\n') if line.strip()]
        for line in lines:
            try:
                record = json.loads(line)
                errors = _validate_record(record)
                if errors:
                    validation_failures += 1
                total_records += 1
            except json.JSONDecodeError:
                validation_failures += 1
    except Exception as e: # render_claim_list raises on an invalid record
        validation_failures += 1
        print(f'SC-005 {fixture_file.name}: {type(e).__name__}: {e}')

if validation_failures == 0 and total_records > 0:
    print(f'SC-005 claim-list sweep: {len(fixture_files)} fixtures, {total_records} records, 0 validation failures')
    sys.exit(0)
else:
    print(f'SC-005 claim-list sweep: {len(fixture_files)} fixtures, {total_records} records, {validation_failures} FAILURES')
    sys.exit(1)
"; then
  assert "T055: claim-list sweep validates all records (SC-005)" 0
else
  assert "T055: claim-list sweep validates all records (SC-005)" 1
fi

# ---------------------------------------------------------------------------
# 45. T048: Regeneration-diff check for --emit-readme-example registrar-hedge
# Re-run python3 run.py --emit-readme-example registrar-hedge and diff its output
# against the current README.md marker block — they must match exactly
# ---------------------------------------------------------------------------
SC_RUN_PY="$SKILL_DIR/benchmarks/semantic-compression/run.py"
if [ -f "$SC_RUN_PY" ]; then
  # Regenerate into the temp dir; tracked results/ files are never written here
  python3 "$SC_RUN_PY" --emit-readme-example registrar-hedge --out-dir "$smoke_tmp" > /dev/null 2>&1
  rc=$?

  if [ "$rc" -eq 0 ]; then
    # Generated output lives in the temp dir
    generated_file="$smoke_tmp/readme_example.md"
    if [ -f "$generated_file" ]; then
      # Extract content between markers in README.md
      readme_block=$(sed -n '/<!-- README-EXAMPLE:START -->/,/<!-- README-EXAMPLE:END -->/p' "README.md" | \
        sed '1d;$d')  # Remove the marker lines themselves

      # Extract content from the generated file (everything)
      generated_content=$(cat "$generated_file")

      # Normalize whitespace into two temp files and diff them
      printf '%s\n' "$readme_block" | sed 's/[[:space:]]*$//' > "$smoke_tmp/t048_readme.txt"
      printf '%s\n' "$generated_content" | sed 's/[[:space:]]*$//' > "$smoke_tmp/t048_generated.txt"
      diff "$smoke_tmp/t048_readme.txt" "$smoke_tmp/t048_generated.txt" > /dev/null 2> "$smoke_tmp/t048_diff.err"
      diff_rc=$?

      if [ "$diff_rc" -eq 0 ]; then
        assert "T048: regeneration-diff registrar-hedge example matches README" 0
      elif [ "$diff_rc" -eq 1 ]; then
        assert "T048: regeneration-diff registrar-hedge example matches README" 1
        echo " (diffs detected between generated and README marker block)"
      else
        assert "T048: regeneration-diff registrar-hedge example matches README" 1
        echo " (diff comparison error, exit $diff_rc: $(cat "$smoke_tmp/t048_diff.err"))"
      fi
    else
      assert "T048: regeneration-diff registrar-hedge example matches README" 1
      echo " (results/readme_example.md not found after regeneration)"
    fi
  else
    assert "T048: regeneration-diff registrar-hedge example matches README" 1
    echo " (run.py --emit-readme-example registrar-hedge failed with exit code $rc)"
  fi
else
  echo "SKIP T048 regeneration-diff (run.py not found)"
fi

# ---------------------------------------------------------------------------
# 46. Ratchet: lint all semantic-compression renderings/*/standard.md files
# and compare per-rule violation counts to tests/renderings_lint_baseline.json
# (part 2 of #22's fix). A rule above its baseline count, or a rule absent
# from the baseline with any violations, fails. A rule below baseline prints
# an info line suggesting a refresh. SMOKE_UPDATE_RENDERINGS_BASELINE=1
# rewrites the baseline from the measured counts and passes.
# ---------------------------------------------------------------------------
renderings_dir="$SKILL_DIR/benchmarks/semantic-compression"
rl_tags="$smoke_tmp/renderings_tags.txt"
: > "$rl_tags"
if [ -d "$renderings_dir" ]; then
  rl_list="$smoke_tmp/renderings_list.txt"
  find "$renderings_dir" -path '*/renderings/*' -name standard.md > "$rl_list"
  rl_total=0
  rl_violating=0
  rl_violations=0
  while IFS= read -r rl_file; do
    rl_total=$((rl_total + 1))
    rl_output=$(python3 "$SKILL_DIR/tests/lint_outline.py" "$rl_file" 2>&1)
    rl_count=$(printf '%s\n' "$rl_output" | grep -c '\[R[0-9]*\]')
    if [ "$rl_count" -gt 0 ]; then
      rl_violating=$((rl_violating + 1))
      rl_violations=$((rl_violations + rl_count))
      printf '%s\n' "$rl_output" | grep -o '\[R[0-9]*\]' >> "$rl_tags"
    fi
  done < "$rl_list"
  echo "smoke(info): renderings lint (standard only) — $rl_total files, $rl_violating with violations, $rl_violations total violations"
  echo "smoke(info): violations per rule:"
  sort "$rl_tags" | uniq -c | sed 's/^/smoke(info):   /'
else
  echo "smoke(info): renderings lint — 0 files, 0 with violations, 0 total violations (no semantic-compression dir)"
fi

# Compare (or rewrite) per-rule counts. Python prints one line per finding:
# "over RULE MEASURED BASELINE", "under RULE MEASURED BASELINE",
# "updated PATH", or "missing PATH".
rl_baseline="$SKILL_DIR/tests/renderings_lint_baseline.json"
rl_ratchet="$smoke_tmp/renderings_ratchet.txt"
python3 - "$rl_tags" "$rl_baseline" "${SMOKE_UPDATE_RENDERINGS_BASELINE:-0}" > "$rl_ratchet" <<'PY'
import json, os, re, sys
tags_path, baseline_path, update = sys.argv[1], sys.argv[2], sys.argv[3] == '1'
measured = {}
with open(tags_path, encoding='utf-8') as f:
    for line in f:
        m = re.match(r'\[(R\d+)\]', line.strip())
        if m:
            measured[m.group(1)] = measured.get(m.group(1), 0) + 1
if update:
    with open(baseline_path, 'w', encoding='utf-8') as f:
        f.write(json.dumps({'per_rule': measured, 'total': sum(measured.values())},
                           indent=2, sort_keys=True) + '\n')
    print(f'updated {baseline_path}')
    sys.exit(0)
if not os.path.isfile(baseline_path):
    print(f'missing {baseline_path}')
    sys.exit(0)
with open(baseline_path, encoding='utf-8') as f:
    baseline = json.load(f).get('per_rule', {})
for rule in sorted(set(measured) | set(baseline)):
    got, base = measured.get(rule, 0), baseline.get(rule, 0)
    if got > base:
        print(f'over {rule} {got} {base}')
    elif got < base:
        print(f'under {rule} {got} {base}')
PY
rl_rc=$?
rl_over=0
if [ "$rl_rc" -ne 0 ]; then
  assert "renderings lint ratchet ran (python3 exit $rl_rc)" 1
  rl_over=1
fi
while read -r rl_kind rl_rule rl_got rl_base; do
  case "$rl_kind" in
    over)
      assert "renderings lint ratchet: $rl_rule $rl_got violations > baseline $rl_base" 1
      rl_over=1
      ;;
    under)
      echo "smoke(info): renderings lint $rl_rule $rl_got < baseline $rl_base — refresh with SMOKE_UPDATE_RENDERINGS_BASELINE=1"
      ;;
    updated)
      echo "smoke(info): renderings lint baseline rewritten: $rl_rule"
      ;;
    missing)
      assert "renderings lint baseline exists: $rl_rule" 1
      rl_over=1
      ;;
  esac
done < "$rl_ratchet"
[ "$rl_over" -eq 0 ] && assert "renderings lint at or below baseline" 0

# ---------------------------------------------------------------------------
# Drill-down fixtures: positive hierarchical replies lint clean
# (quote-fence fixtures, R5 negatives and checker rejections are covered by pytest)
# ---------------------------------------------------------------------------
dd_dir="$SKILL_DIR/tests/fixtures/drilldown"
dd_bad=0
dd_n=0
if [ -d "$dd_dir" ]; then
  while IFS=$'\t' read -r dd_case dd_width; do
    dd_n=$((dd_n + 1))
    python3 "$SKILL_DIR/tests/lint_outline.py" --width "$dd_width" < "$dd_dir/$dd_case/expected.md" > /dev/null 2>&1 && rc=0 || rc=$?
    if [ "$rc" -ne 0 ]; then
      assert "drilldown fixture lints clean: $dd_case" 1
      dd_bad=1
    fi
  done < <(python3 - "$dd_dir" <<'PY'
import json, os, sys
root = sys.argv[1]
for name in sorted(os.listdir(root)):
    d = os.path.join(root, name)
    cj = os.path.join(d, "case.json")
    if not os.path.isfile(cj):
        continue
    c = json.load(open(cj, encoding="utf-8"))
    if c["case_type"] != "positive" or c.get("assertion") != "hierarchical":
        continue
    if c.get("r5_counts", {}).get("expect_r5"):
        continue
    print(name + "\t" + str(c["width"]))
PY
)
  [ "$dd_n" -gt 0 ] && [ "$dd_bad" -eq 0 ] && assert "drilldown positive fixtures lint clean ($dd_n)" 0
else
  assert "drilldown fixtures directory exists" 1
fi

# ---------------------------------------------------------------------------
# Label style and Needs operator fixtures (spec 009)
# ---------------------------------------------------------------------------
for fx in good_label_style good_needs_operator; do
  fixture_file="$SKILL_DIR/tests/fixtures/$fx.md"
  if [ -f "$fixture_file" ]; then
    python3 "$SKILL_DIR/tests/lint_outline.py" "$fixture_file" >/dev/null 2>&1; rc=$?
    [ "$rc" -eq 0 ] && assert "$fx.md lints clean (exit 0)" 0 || assert "$fx.md lints clean (exit 0)" 1
  else
    assert "$fx.md exists" 1
  fi
done

fixture_file="$SKILL_DIR/tests/fixtures/bad_label_style_wordy.md"
if [ -f "$fixture_file" ]; then
  python3 "$SKILL_DIR/tests/lint_outline.py" "$fixture_file" >"$smoke_tmp/label_wordy.out" 2>&1; rc=$?
  [ "$rc" -eq 1 ] && grep -q "\[R7\]" "$smoke_tmp/label_wordy.out" && assert "bad_label_style_wordy.md fails with R7" 0 || assert "bad_label_style_wordy.md fails with R7" 1
else
  assert "bad_label_style_wordy.md exists" 1
fi

# ---------------------------------------------------------------------------
# Qualifier-drop check: source text vs. outline
# ---------------------------------------------------------------------------
qualifier_dir="$SKILL_DIR/tests/fixtures/qualifier"
python3 "$SKILL_DIR/tests/qualifier_check.py" "$qualifier_dir/source.md" "$qualifier_dir/good_qualifier.md" >"$smoke_tmp/qualifier_good.out" 2>&1; rc=$?
[ "$rc" -eq 0 ] && grep -q "PASS (0 dropped, 5 kept" "$smoke_tmp/qualifier_good.out" && assert "good_qualifier.md keeps every qualifier" 0 || assert "good_qualifier.md keeps every qualifier" 1
python3 "$SKILL_DIR/tests/qualifier_check.py" "$qualifier_dir/source.md" "$qualifier_dir/bad_qualifier.md" >"$smoke_tmp/qualifier_bad.out" 2>&1; rc=$?
[ "$rc" -eq 1 ] && grep -q "FAIL (4 dropped" "$smoke_tmp/qualifier_bad.out" && assert "bad_qualifier.md reports four drops" 0 || assert "bad_qualifier.md reports four drops" 1

# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------
echo
echo "---"
echo "smoke: $PASS pass, $FAIL fail"
[ "$FAIL" -eq 0 ] && exit 0 || exit 1
