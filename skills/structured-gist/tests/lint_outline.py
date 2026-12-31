#!/usr/bin/env python3
"""
Deterministic conformance linter for structured-gist outline format.
Pure Python 3 stdlib, no external dependencies, no randomness, no network.
"""

import sys
import re
import shutil
import os
from typing import List, Tuple, Optional
from math import gcd
from functools import reduce


# Type: violation = (lineno: int, rule_id: str, message: str)
Violation = Tuple[int, str, str]

# Default max line width for R11 (block-mode line wrap)
DEFAULT_MAX_LINE_WIDTH = 64

# `auto` width: clamp(cols - AUTO_GUTTER, AUTO_MIN_WIDTH, AUTO_MAX_WIDTH)
AUTO_GUTTER = 8
AUTO_MIN_WIDTH = 32
AUTO_MAX_WIDTH = 120


_RESPONSIVE_ITEM = re.compile(r'^(\s*)-\s+(.*)$')

# Roman enumerators, 1 to 39. L., C., D. and M. on their own stay letters.
_UROMAN = re.compile(r'^(?=[IVX])X{0,3}(?:IX|IV|V?I{0,3})\.\s+')
_LROMAN = re.compile(r'^(?=[ivx])x{0,3}(?:ix|iv|v?i{0,3})\.\s+')


def _looks_like_ladder_marker(s: str) -> bool:
    """
    True if `s` (already stripped of a GFM '- ' list-item prefix) itself
    starts with a NON-dash ladder glyph — attribute (`▸`), hook (`↪`/`→`),
    or an ordinal/nominal enumerator (`I.`/`A.`/`i.`/`a.`). This is the
    `responsive`-mode detection signal (SKILL.md `## Render modes`): only
    `responsive` syntax ever puts a marker glyph directly after a GFM `- `
    bullet — `inline` mode emits the bare glyph with no leading dash, so a
    plain inline outline never matches and stays inline (conservative
    detection, per SKILL.md `responsive` mode spec).
    """
    if s.startswith('▸ ') or s.startswith('↪ ') or s.startswith('→ '):
        return True
    if _UROMAN.match(s) or _LROMAN.match(s):
        return True
    if re.match(r'^[A-Z]\.\s+', s):
        return True
    if re.match(r'^[a-z]\.\s+', s):
        return True
    return False


_BOLD_ONLY = re.compile(r'^\*\*[^*].*\*\*$')

# Label style (SKILL.md `## Render modes`): an attribute written as one
# single-backtick span. A double-backtick span is the escape for a command
# that carries children, so it is never read as a label.
_CODE_ONLY = re.compile(r'^`[^`]+`$')
_DOUBLE_CODE_ONLY = re.compile(r'^``([^`]+)``$')


def _auto_width() -> int:
    """
    Resolve `auto` to a line-width budget from the terminal width.

    Terminal columns come from shutil.get_terminal_size(), which reads
    COLUMNS first and then the real tty. The (0, 0) fallback is a sentinel
    for "no terminal width known": it resolves to DEFAULT_MAX_LINE_WIDTH
    (64) unclamped. A known width resolves to
    clamp(cols - AUTO_GUTTER, AUTO_MIN_WIDTH, AUTO_MAX_WIDTH).
    """
    try:
        cols = shutil.get_terminal_size(fallback=(0, 0)).columns
    except Exception:
        return DEFAULT_MAX_LINE_WIDTH
    if cols <= 0:
        return DEFAULT_MAX_LINE_WIDTH
    return max(AUTO_MIN_WIDTH, min(cols - AUTO_GUTTER, AUTO_MAX_WIDTH))


def resolve_width(width: Optional[str] = None) -> int:
    """
    Resolve the R11 line-width budget from multiple sources.
    Resolution order (highest priority first):
    1. Explicit width argument (int or str "N" or "auto")
    2. Environment variable STRUCTURED_GIST_WIDTH
    3. Default constant DEFAULT_MAX_LINE_WIDTH (64)

    Special values:
    - "auto" → _auto_width(): clamp(cols - 8, 32, 120), or 64 when no
      terminal width is known
    - An explicit integer N is used as given (no clamp)
    - Invalid/non-positive values → DEFAULT_MAX_LINE_WIDTH

    Args:
        width: explicit width (int, str "N", or "auto"), or None to use env/default

    Returns:
        int: positive line-width budget; never raises
    """
    # Try explicit width argument first
    if width is not None:
        if isinstance(width, int):
            if width > 0:
                return width
            else:
                return DEFAULT_MAX_LINE_WIDTH
        if isinstance(width, str):
            if width.lower() == "auto":
                return _auto_width()
            # Try to parse as integer
            try:
                val = int(width)
                if val > 0:
                    return val
            except (ValueError, TypeError):
                pass
            # Invalid string → fallback
            return DEFAULT_MAX_LINE_WIDTH

    # Try environment variable
    env_width = os.environ.get('STRUCTURED_GIST_WIDTH')
    if env_width:
        if env_width.lower() == "auto":
            return _auto_width()
        try:
            val = int(env_width)
            if val > 0:
                return val
        except (ValueError, TypeError):
            pass

    # Fallback to default
    return DEFAULT_MAX_LINE_WIDTH


def _looks_like_bold_attr(s: str) -> bool:
    """
    True if `s` is a single bold span and nothing else — the glyph-free
    `responsive`-mode attribute convention (SKILL.md v0.3.9, `## Render
    modes`): `- **Bold Name**` at depth >= 1, no literal `▸`. A depth-0
    concept is also often bold (`- **Title**`) but must stay family
    'dash' there, so every caller gates this on depth >= 1.
    """
    return bool(_BOLD_ONLY.match(s.strip()))


def _label_style_rows(raw_lines: List[str]) -> set:
    """
    Indexes (into raw_lines) of the label-style attributes, or an empty set.

    An unfenced outline is in the label style when it holds no marked
    attribute (no bold-only item at depth >= 1, no `▸` item). In such an
    outline, a list item at depth >= 1 whose whole content is one
    single-backtick span is an attribute when the next list item is deeper.
    With no deeper next item it is an explanation leaf and is not returned.
    Lines that are not list items are skipped in the look-ahead.
    """
    items = []  # (raw index, depth, content)
    for idx, line in enumerate(raw_lines):
        m = _RESPONSIVE_ITEM.match(line)
        if m:
            items.append((idx, len(m.group(1)) // 2, m.group(2).strip()))
    for _idx, depth, content in items:
        if content.startswith('▸ ') or (depth >= 1 and _looks_like_bold_attr(content)):
            return set()
    rows = set()
    for pos, (idx, depth, content) in enumerate(items):
        if depth < 1 or not _CODE_ONLY.match(content):
            continue
        if pos + 1 < len(items) and items[pos + 1][1] > depth:
            rows.add(idx)
    return rows


def _plain_newlines(text: str) -> str:
    """Drop a byte order mark and turn CRLF/CR into LF: neither is outline content."""
    return text.lstrip('\ufeff').replace('\r\n', '\n').replace('\r', '\n')


_FENCE = re.compile(r'^(`{3,}|~{3,})')
_LINE = re.compile(r'([^\r\n]*)(\r\n|\r|\n|\Z)')


def _closes_fence(line: str, fence: str) -> bool:
    """True if `line` is a bare fence of the same character, at least as long."""
    mark = line.rstrip()
    return mark.startswith(fence) and not mark.strip(fence[0])


def outline_source_rows(text: str) -> Tuple[List[Tuple[int, str, bool]], bool]:
    """
    Find the outline lines in a text. Returns (rows, is_block_mode).

    A row is (offset, line, follows_blank), with the line as the source has
    it: text[offset:offset + len(line)] == line. The rows are the non-blank
    lines of the first fenced block, or of the whole text when there is no
    fenced block with content. A tilde block must start with a concept. A byte order mark and the line ends (LF, CRLF,
    CR) are not part of any row.
    """
    inside: List[Tuple[int, str, bool]] = []
    everything: List[Tuple[int, str, bool]] = []
    fence = ''

    def is_outline() -> bool:
        # `block` mode is written with backticks. A tilde block counts only
        # when it opens with a concept, so other code hides no outline.
        return bool(inside) and (fence[0] == '`' or inside[0][1].lstrip().startswith('- '))

    follows_blank = True
    pos = len(text) - len(text.lstrip('\ufeff'))
    while pos < len(text):
        m = _LINE.match(text, pos)
        line = m.group(1)
        if line.strip():
            everything.append((pos, line, follows_blank))
            if not fence:
                opening = _FENCE.match(line)
                fence = opening.group(1) if opening else ''
            elif _closes_fence(line, fence):
                if is_outline():
                    break
                inside.clear()
                fence = ''
            else:
                inside.append((pos, line, follows_blank))
        follows_blank = not line.strip()
        pos = m.end()
    return (inside, True) if is_outline() else (everything, False)


def code_leaf_rows(lines: List[str]) -> set:
    """
    Indexes of the lines that belong to fenced code inside an outline. SKILL.md
    `## Leaf preservation` and `## Drill-down` make such code an intact leaf,
    so its lines hold no nodes and no width budget. A fence that never closes
    is not code: its lines are linted as before.
    """
    rows: set = set()
    i = 0
    while i < len(lines):
        m = _FENCE.match(lines[i].lstrip())
        end = next((j for j in range(i + 1, len(lines))
                    if _closes_fence(lines[j].lstrip(), m.group(1))), None) if m else None
        if end is not None:
            rows.update(range(i, end + 1))
            i = end
        i += 1
    return rows


def _expand_indent(line: str, tab: int) -> str:
    """Leading tabs as spaces. Left as a tab, the line has no known marker and
    folds into the node above it unchecked."""
    return re.sub(r'^[ \t]+', lambda m: m.group(0).expandtabs(tab), line)


def extract_outline_from_text(text: str) -> Tuple[List[str], bool]:
    """
    Extract outline lines from text.
    - If text contains a fenced block (backticks or tildes), extract the lines INSIDE the first one.
    - Otherwise, detect `responsive` mode (a genuine GFM list, 2-space-per-rung
      indent, ladder glyph inside each item's content — SKILL.md `## Render
      modes`) vs. plain `inline` lines, and use all non-empty lines either way.
    Returns (lines, is_block_mode) where lines have leading/trailing whitespace
    preserved (rewritten to their block-equivalent form when the source was
    `responsive`, so R1-R10 validate identically) and is_block_mode is True
    only when the lines came from a fenced block (block render mode — the
    surface R11 line-wrap rule applies to; `inline` AND `responsive` modes
    wrap themselves — GitHub markdown / the chat renderer respectively — per
    SKILL.md `## Spacing` + `## Render modes`, so R11 does not apply to
    either).
    """
    rows, is_block_mode = outline_source_rows(text)
    source_lines = [line for _offset, line, _follows_blank in rows]
    # A tab counts as 4 columns, as in Markdown: one rung in `block`.
    raw_lines = [_expand_indent(line, 4) for line in source_lines]
    if is_block_mode:
        return raw_lines, True

    # No fence: either `inline` (raw ladder glyphs, no list wrapper) or
    # `responsive` (real GFM list items, marker glyph inside each item's
    # content). Detect responsive by scanning for a '- ' list item whose
    # content itself starts with a non-dash ladder glyph — a shape `inline`
    # mode never produces (see `_looks_like_ladder_marker`).
    label_rows = _label_style_rows(raw_lines)
    is_responsive = bool(label_rows)
    for line in raw_lines:
        if is_responsive:
            break
        m = _RESPONSIVE_ITEM.match(line)
        if not m:
            continue
        depth = len(m.group(1)) // 2
        content = m.group(2)
        if _looks_like_ladder_marker(content) or (depth >= 1 and _looks_like_bold_attr(content)):
            is_responsive = True
            break

    if not is_responsive:
        return raw_lines, False

    # One tab is one rung here too, and a `responsive` rung is 2 spaces.
    raw_lines = [_expand_indent(line, 2) for line in source_lines]

    # Rewrite each responsive GFM list-item line into its block-equivalent
    # form: depth = (list-item's own leading spaces) // 2 (GFM-standard
    # rung for a '- ' bullet), then re-indent at 4 spaces/rung (this
    # linter's internal unit) and drop the list bullet — re-adding a bare
    # '- ' only for a depth-0 concept, whose content has no glyph of its
    # own (the list bullet AND the concept marker are both '-'). Every
    # deeper item's content already starts with its own ladder glyph, so
    # it needs only the re-indent. A depth>=1 bold-only attribute (v0.3.9
    # glyph-free convention, no literal `▸`) has no glyph of its own
    # either — re-add the `▸ ` glyph here so family/R1 validation treats
    # it as 'attr', same as block/inline mode would.
    rewritten = []
    for idx, line in enumerate(raw_lines):
        m = _RESPONSIVE_ITEM.match(line)
        if not m:
            rewritten.append(line)
            continue
        indent_str, content = m.group(1), m.group(2)
        depth = len(indent_str) // 2
        if idx in label_rows:
            # Label-style attribute: drop the backticks so R7, R9, R12, R13
            # and R14 read the label text as they read a bold label.
            rewritten.append(' ' * (depth * 4) + '▸ ' + content.strip()[1:-1])
        elif _looks_like_ladder_marker(content):
            rewritten.append(' ' * (depth * 4) + content)
        elif depth >= 1 and _looks_like_bold_attr(content):
            rewritten.append(' ' * (depth * 4) + '▸ ' + content)
        elif depth >= 1 and _DOUBLE_CODE_ONLY.match(content.strip()):
            # A command with children, written as a double-backtick span so
            # it is never a label. The rules strip only single-backtick
            # spans, so rewrite it to one.
            inner = _DOUBLE_CODE_ONLY.match(content.strip()).group(1)
            rewritten.append(' ' * (depth * 4) + '↪ `' + inner + '`')
        elif depth >= 1:
            # Glyph-free responsive-mode explanation leaf (SKILL.md v0.3.9):
            # plain prose item, no literal `↪`. Re-add it so family/R1
            # validation (and the R7/R9 arrow exemptions) treat it as the
            # explanation node it is, same as block/inline mode would.
            rewritten.append(' ' * (depth * 4) + '↪ ' + content)
        else:
            rewritten.append(' ' * (depth * 4) + '- ' + content)
    return rewritten, False


def parse_line(line: str, unit: int = 2) -> Tuple[int, str, str]:
    """
    Parse a single outline line.
    Returns (depth, family, text) where:
    - depth = (count of leading spaces) // unit
    - family = marker type ('dash', 'arrow', 'attr', 'uroman', 'ualpha', 'lroman', 'lalpha', 'unknown')
    - text = content after the marker (stripped of marker and surrounding **)
    """
    # Count leading spaces
    stripped = line.lstrip(' ')
    leading_spaces = len(line) - len(stripped)
    depth = leading_spaces // unit

    # Now parse the family and text from the stripped line
    s = stripped

    if not s:
        return depth, 'unknown', ''

    # Test order matters: roman before single-letter alpha

    # Check for hook arrow (↪ primary) or plain arrow (→ legacy-tolerated)
    if s.startswith('↪ '):
        text = s[2:].strip()
        return depth, 'arrow', text
    if s.startswith('→ '):
        text = s[2:].strip()
        return depth, 'arrow', text

    # Check for attribute marker (▸ - U+25B8)
    if s.startswith('▸ '):
        text = s[2:].strip()
        return depth, 'attr', text

    # Check for uppercase roman numeral (I, II, III, ..., XXXIX)
    uroman_match = _UROMAN.match(s)
    if uroman_match:
        text = s[len(uroman_match.group(0)):].strip()
        return depth, 'uroman', text

    # Check for single uppercase letter (A-Z) followed by period and space (but not roman)
    if re.match(r'^[A-Z]\.\s+', s):
        match = re.match(r'^[A-Z]\.\s+', s)
        text = s[len(match.group(0)):].strip()
        return depth, 'ualpha', text

    # Check for lowercase roman numeral (i, ii, iii, ..., xxxix)
    lroman_match = _LROMAN.match(s)
    if lroman_match:
        text = s[len(lroman_match.group(0)):].strip()
        return depth, 'lroman', text

    # Check for single lowercase letter (a-z) followed by period and space
    if re.match(r'^[a-z]\.\s+', s):
        match = re.match(r'^[a-z]\.\s+', s)
        text = s[len(match.group(0)):].strip()
        return depth, 'lalpha', text

    # Check for dash
    if s.startswith('- '):
        text = s[2:].strip()
        # Strip surrounding ** if present
        if text.startswith('**') and text.endswith('**'):
            text = text[2:-2]
        return depth, 'dash', text

    # Check for bullet (•)
    if s.startswith('• '):
        text = s[2:].strip()
        return depth, 'bullet', text

    return depth, 'unknown', s


def count_words(text: str) -> int:
    """Count whitespace-separated words in text, after stripping ** if present."""
    if text.startswith('**') and text.endswith('**'):
        text = text[2:-2]
    return len(text.split()) if text.strip() else 0


_STRAY_LEADING_MARKER = re.compile(r'^(•|→|↪|▸|-)\s')


def r9_arrow_chain_violation(text: str) -> Optional[str]:
    """
    Return a short reason string if an arrow-family (`↪`/leading `→`) node's
    TEXT itself chains multiple facts under one marker — SKILL.md R9: "A
    chained mid-line → (X → Y; Z → W) packs multiple facts under one marker
    and trips R9 the same way, while a single X → Y causality idiom (≤2-word
    tail) stays exempt." Two chain shapes trip this:
    - 2+ mid-line `→` occurrences (e.g. "first fact → changed; second fact →
      broke")
    - a `;`-joined run of 3+ facts (2+ semicolons), arrows or not (e.g.
      "first fact; second fact; third fact")
    A single arrow with no semicolon, or a single semicolon splitting only
    two facts, stays exempt — the one-arrow / short-compound-sentence
    idiom the `↪` leaf is meant to carry.
    """
    # strip inline code spans and HTML entities, same as r9_delimiter_violation
    t = re.sub(r'`[^`]*`', '', text)
    t = re.sub(r'&#?\w+;', ' ', t)
    if t.startswith('**') and t.endswith('**'):
        t = t[2:-2]

    arrow_count = len(re.findall(r'→', t))
    if arrow_count >= 2:
        return f"{arrow_count} mid-line arrows chain multiple facts under one marker — nest each as a child"

    segment_count = len([seg for seg in t.split(';') if seg.strip()])
    if segment_count >= 3:
        return f"{segment_count} facts joined by ';' under one marker — nest each as a child"

    return None


def r9_delimiter_violation(text: str) -> Optional[str]:
    """
    Return a short reason string if `text` appends >2 words after a delimiter
    (spaced dash, colon, semicolon, arrow) or inside a parenthetical, else None.
    Inline code spans are stripped first. Caller must skip arrow-family nodes.
    """
    # strip inline code spans so file:line / code delimiters don't count
    t = re.sub(r'`[^`]*`', '', text)
    # strip HTML entities (&amp; &#x27; &gt;) — their trailing ';' is not a prose
    # semicolon and must not trip the delimiter scan ()
    t = re.sub(r'&#?\w+;', ' ', t)
    # strip surrounding bold if present
    if t.startswith('**') and t.endswith('**'):
        t = t[2:-2]
    # 1) parentheticals: >2 words inside any (...) group
    for m in re.finditer(r'\(([^)]*)\)', t):
        if len(m.group(1).split()) > 2:
            return f"parenthetical with {len(m.group(1).split())} words (>2) — nest as a child"
    # remove parentheticals before the delimiter scan
    t2 = re.sub(r'\([^)]*\)', '', t)
    # 2) delimiters: first occurrence of spaced dash / colon / semicolon / arrow
    # space-flanked dash forms: ' - ', ' – ', ' — '
    delim_re = re.compile(r'\s[-–—]\s|:|;|→')
    m = delim_re.search(t2)
    if m:
        tail = t2[m.end():]
        n = len(tail.split())
        if n > 2:
            d = m.group(0).strip() or '-'
            return f"'{d}' followed by {n} words (>2) — nest the tail as a child"
    return None


def r17_comma_chain(text: str) -> Optional[str]:
    """
    Return a short reason string if an explanation leaf's TEXT holds 2+
    commas — the comma-split shape of issue #9 (a `↪` sentence listing
    several facts that should nest as children). Inline code spans, HTML
    entities, double-quoted strings and parentheticals are stripped first
    (same stripping as R9), so commas inside them never count.
    """
    t = re.sub(r'`[^`]*`', '', text)
    t = re.sub(r'&#?\w+;', ' ', t)
    if t.startswith('**') and t.endswith('**'):
        t = t[2:-2]
    t = re.sub(r'"[^"]*"', ' ', t)
    t = re.sub(r'\([^)]*\)', ' ', t)
    comma_count = t.count(',')
    if comma_count >= 2:
        return f"{comma_count} commas chain several facts in one explanation — consider nesting each as a child"
    return None


_LETTER_FAMILY = {'uroman': 'ualpha', 'lroman': 'lalpha'}


def _parse_outline(text: str):
    """
    Shared parse for lint_text and lint_advisories.

    Returns (parsed, raw_line_info, is_block_mode), or None when the text
    holds no outline lines. parsed rows are (lineno, depth, family, text,
    line); raw_line_info rows are (merged_lineno, raw_line, is_continuation,
    marker_indent).
    """
    outline_lines, is_block_mode = extract_outline_from_text(text)
    code = code_leaf_rows(outline_lines)
    outline_lines = [line for i, line in enumerate(outline_lines) if i not in code]
    if not outline_lines:
        return None

    # Step 1: Merge continuation lines into marker lines.
    # A continuation line is one whose parse_line returns family='unknown'.
    # We build merged_lines by keeping only marker-bearing lines.
    # Continuation lines are either dropped or appended to the preceding marker line's text.
    # raw_line_info tracks each PHYSICAL line (marker or continuation) against
    # the merged_lines index it folds into, plus its owning marker's indent —
    # R11 (block-mode line wrap) needs physical-line width + indent, which the
    # merge step below discards.
    merged_lines = []
    raw_line_info = [] # (merged_lineno, raw_line, is_continuation, marker_indent)
    owning_indent = None
    for line in outline_lines:
        # Check if this line has a marker by parsing with unit=2 (temporary)
        _, family, _ = parse_line(line, unit=2)
        if family != 'unknown':
            # This is a marker line; add it
            merged_lines.append(line)
            owning_indent = len(line) - len(line.lstrip(' '))
            raw_line_info.append((len(merged_lines), line, False, owning_indent))
        else:
            # This is a continuation line (markerless)
            if merged_lines:
                # Append stripped text to the previous marker line's text
                # (We'll re-parse the whole thing below with the correct unit)
                merged_lines[-1] = merged_lines[-1] + ' ' + line.strip()
                raw_line_info.append((len(merged_lines), line, True, owning_indent))
            # else: continuation is first line, keep it for potential error flagging below

    # Step 2: Compute indent unit from marker-bearing lines ONLY
    # This prevents continuation lines from polluting the GCD
    leading_spaces_list = []
    for line in merged_lines:
        stripped = line.lstrip(' ')
        leading_spaces = len(line) - len(stripped)
        if leading_spaces > 0:
            leading_spaces_list.append(leading_spaces)

    if leading_spaces_list:
        unit = reduce(gcd, leading_spaces_list)
    else:
        unit = 2 # fallback if no indented lines

    # Step 3: Parse all lines (merged_lines only) and apply rules
    parsed = []
    last_letters: List[str] = [] # last letter marker seen at each open depth ('' = none)
    for i, line in enumerate(merged_lines):
        depth, family, text = parse_line(line, unit=unit)
        # I., V. and X. read as roman on their own. Right after H., U. or W.
        # they are the next letter of a lettered list.
        marker = line.split('.')[0].strip()
        del last_letters[depth + 1:]
        last_letters += [''] * (depth + 1 - len(last_letters))
        if family in _LETTER_FAMILY and last_letters[depth] and marker == chr(ord(last_letters[depth]) + 1):
            family = _LETTER_FAMILY[family]
        if family in ('ualpha', 'lalpha'):
            last_letters[depth] = marker
        parsed.append((i + 1, depth, family, text, line)) # lineno is 1-indexed within merged

    return parsed, raw_line_info, is_block_mode


def lint_text(text: str, width: Optional[str] = None) -> List[Violation]:
    """
    Lint an outline text and return list of violations.

    Args:
        text: outline text to lint
        width: optional R11 line-width budget (int, str "N", or "auto");
               None → use env STRUCTURED_GIST_WIDTH or default 64

    Returns:
        list of (lineno, rule_id, message) violations. Text without any
        outline line gives one NO_OUTLINE entry at line 0, never an empty list.
    """
    result = _parse_outline(text)
    if result is None or not result[0]:
        return [(0, 'NO_OUTLINE', "no outline found: no line starts with an outline marker "
                 "(only the first code block is read when the text has one)")]
    parsed, raw_line_info, is_block_mode = result

    violations: List[Violation] = []

    # Pre-compute parent info for each line
    parent_info = {} # lineno -> (parent_depth, parent_family)
    for i, (lineno, depth, _family, _text, _) in enumerate(parsed):
        if depth == 0:
            parent_info[lineno] = (None, None)
        else:
            # Find the nearest ancestor with depth < current depth
            parent_depth = None
            parent_family = None
            for j in range(i - 1, -1, -1):
                prev_lineno, prev_depth, prev_family, _, _ = parsed[j]
                if prev_depth < depth:
                    parent_depth = prev_depth
                    parent_family = prev_family
                    break
            parent_info[lineno] = (parent_depth, parent_family)

    # FR-003a rule-identifier allocation:
    # R16 = depth-indent rule (issue #6)
    # R17 = comma-split rule (issue #9) — implemented as advisory-only in
    #       lint_advisories(), never returned here. Blocked from error
    #       promotion until hedge detection exists (issue #9 comment).

    # R1: ladder-by-depth (NEW: bullet invalid at all depths, arrow valid at any depth, attr valid at depth>=1)
    for lineno, depth, family, _text, _line in parsed:
        valid_families = set()
        if depth == 0:
            valid_families = {'dash'}
        elif depth == 1:
            valid_families = {'uroman', 'ualpha', 'arrow', 'attr'}
        elif depth >= 2:
            valid_families = {'lroman', 'lalpha', 'arrow', 'attr'}

        if family == 'bullet':
            violations.append((lineno, 'R1', "bullet (•) invalid at any depth"))
        elif family not in valid_families:
            violations.append((lineno, 'R1', f"invalid family '{family}' at depth {depth}"))

    # R2: no skipped rungs
    for i, (lineno, depth, _family, _text, _line) in enumerate(parsed):
        if i > 0:
            prev_lineno, prev_depth, prev_family, _, _ = parsed[i - 1]
            if depth > prev_depth + 1:
                violations.append((lineno, 'R2', f"skipped rung (depth {depth} after depth {prev_depth})"))

    # R3: REMOVED (block-only means no ** on tops needed)

    # R4 (REVISED): non-leaf arrow must be first child of its parent
    # A leaf arrow (no children) is valid anywhere.
    # A non-leaf arrow (has children) MUST be the first child of its parent.
    for i, (lineno, depth, family, _text, _line) in enumerate(parsed):
        if family == 'arrow':
            # Check if this arrow has children (next line with greater depth)
            has_children = False
            if i + 1 < len(parsed):
                next_lineno, next_depth, next_family, _, _ = parsed[i + 1]
                if next_depth > depth:
                    has_children = True

            # If non-leaf, check that it's the first child of its parent
            if has_children:
                # Find parent (nearest prior line at depth < current depth)
                parent_lineno = None
                parent_depth = None
                for j in range(i - 1, -1, -1):
                    prev_lineno, prev_depth, prev_family, _, _ = parsed[j]
                    if prev_depth < depth:
                        parent_lineno = prev_lineno
                        parent_depth = prev_depth
                        break

                # Find siblings at same depth with same parent appearing before this arrow
                has_earlier_sibling = False
                for j in range(i):
                    sib_lineno, sib_depth, sib_family, _, _ = parsed[j]
                    if sib_depth == depth:
                        # Check if this sibling has the same parent
                        # Find parent of this sibling
                        sib_parent_lineno = None
                        for k in range(j - 1, -1, -1):
                            prev_lineno, prev_depth, prev_family, _, _ = parsed[k]
                            if prev_depth < sib_depth:
                                sib_parent_lineno = prev_lineno
                                break
                        # If same parent, this is an earlier sibling
                        if sib_parent_lineno == parent_lineno:
                            has_earlier_sibling = True
                            break

                if has_earlier_sibling:
                    violations.append((lineno, 'R4', "non-leaf arrow must be first child of its parent"))

    # R5: arrow rarity (bullets gone; count depth-1 NON-arrow enumerator nodes)
    i = 0
    while i < len(parsed):
        lineno, depth, family, text, line = parsed[i]
        if depth == 0 and family == 'dash':
            # This is the start of a block; count arrows and depth-1 NON-arrow enumerators
            block_start = i
            block_end = i + 1
            while block_end < len(parsed):
                next_lineno, next_depth, next_family, _, _ = parsed[block_end]
                if next_depth == 0:
                    break # new top-level block
                block_end += 1

            # Count LEAF arrows (arrow-rarity is about prose sprawl, not
            # structural branch-preview arrows — a non-leaf `↪` that
            # previews its own subtree (R4) IS structure, not extra prose,
            # so it must not count against the ratio the same way a leaf
            # arrow does), against non-arrow nodes at ANY depth in the
            # block (not just depth 1 — a deep tree's enumerators living
            # at depth >= 2 are real structural siblings of depth-2 arrow
            # leaves and must count too, or a perfectly balanced deep
            # outline gets flagged for no reason).
            arrow_count = 0
            non_arrow_count = 0
            for j in range(block_start + 1, block_end):
                _, jdepth, jfamily, _, _ = parsed[j]
                if jfamily == 'arrow':
                    has_children = (
                        j + 1 < block_end and parsed[j + 1][1] > jdepth
                    )
                    if not has_children:
                        arrow_count += 1
                else:
                    non_arrow_count += 1

            if arrow_count > non_arrow_count:
                for j in range(block_start + 1, block_end):
                    _, jdepth, jfamily, jtext, _ = parsed[j]
                    if jfamily == 'arrow':
                        violations.append((parsed[j][0], 'R5', f"too many arrows ({arrow_count}) vs non-arrow nodes ({non_arrow_count}) in block"))
                        break # Report once per block

            i = block_end
        else:
            i += 1

    # R6: sibling family consistency (non-arrow only)
    # Group lines by parent
    sibling_groups = {} # (parent_depth, parent_lineno) -> [(lineno, family, text, is_arrow), ...]
    for i, (lineno, depth, family, text, _line) in enumerate(parsed):
        if depth == 0:
            continue

        # Find parent
        parent_lineno = None
        parent_depth = None
        for j in range(i - 1, -1, -1):
            prev_lineno, prev_depth, prev_family, _, _ = parsed[j]
            if prev_depth < depth:
                parent_lineno = prev_lineno
                parent_depth = prev_depth
                break

        key = (parent_depth, parent_lineno)
        if key not in sibling_groups:
            sibling_groups[key] = []
        sibling_groups[key].append((lineno, family, text, family == 'arrow'))

    # Check consistency within each sibling group
    for _key, siblings in sibling_groups.items():
        non_arrow_families = set(f for _, f, _, is_arrow in siblings if not is_arrow)
        if len(non_arrow_families) > 1:
            # Violation: mixed families among non-arrow siblings
            for lineno, _family, _text, is_arrow in siblings:
                if not is_arrow:
                    families_str = "{" + ", ".join(repr(f) for f in sorted(non_arrow_families)) + "}"
                    violations.append((lineno, 'R6', f"mixed sibling families: {families_str}"))

    # R7: word caps (REVISED: add attr cap ≤4 words; cap all depth>=2 enumerators)
    for lineno, depth, family, text, _line in parsed:
        if family == 'arrow':
            continue # arrows exempt

        word_count = count_words(text)
        max_words = None

        if depth == 0 and family == 'dash':
            max_words = 3
        elif depth == 1 and family in ('attr', 'bullet'):
            # attr at any depth has 4-word cap; bullet (legacy, but here for completeness) has 5
            if family == 'attr':
                max_words = 4
            else:
                max_words = 5
        elif depth >= 2 and family == 'attr':
            max_words = 4
        elif depth >= 2 and family in ('uroman', 'ualpha', 'lroman', 'lalpha'):
            max_words = 6

        if max_words is not None and word_count > max_words:
            violations.append((lineno, 'R7', f"text too wordy ({word_count} words, max {max_words})"))

    # R8: attr cannot nest directly under attr
    for lineno, depth, family, _text, _line in parsed:
        if family == 'attr':
            # Find parent (nearest prior line at depth < current depth)
            parent_family = None
            for i, (parsed_lineno, _parsed_depth, _parsed_family, _, _) in enumerate(parsed):
                if parsed_lineno == lineno:
                    # Found self, now look backward for parent
                    for j in range(i - 1, -1, -1):
                        prev_lineno, prev_depth, prev_family, _, _ = parsed[j]
                        if prev_depth < depth:
                            parent_family = prev_family
                            break
                    break

            if parent_family == 'attr':
                violations.append((lineno, 'R8', "attribute cannot nest directly under attribute; interpose a hook or enumerator"))

    # R9: delimiter-split — a structural (non-arrow) node that appends >2 words
    # after a spaced dash / colon / semicolon / arrow, or inside a parenthetical,
    # should split the tail into a nested child. Arrow (↪) leaves are exempt.
    for lineno, _depth, family, text, _line in parsed:
        if family == 'arrow':
            # Arrow (↪) leaves are the prose home — a colon/dash/arrow
            # *inside* a single sentence is fine (SKILL.md R9 exemptions).
            # But a CHAINED mid-line arrow or ';'-joined multi-fact run
            # packs several facts under one marker and still trips R9.
            reason = r9_arrow_chain_violation(text)
            if reason is not None:
                violations.append((lineno, 'R9', reason))
            continue
        reason = r9_delimiter_violation(text)
        if reason is not None:
            violations.append((lineno, 'R9', reason))

    # R10: double-marker — a non-arrow node whose text BEGINS with a stray
    # marker glyph (• → ↪ ▸ or a leading '- ') is two markers wearing one
    # line: the terminal double-bullet defect (e.g. '- • target').
    # Arrow families (↪/→) are the one legitimate leading-glyph case and are
    # exempt; a mid-text 'X → Y' causality idiom does not start the text, so
    # it never fires here (preserves the single-arrow interaction note).
    for lineno, _depth, family, text, _line in parsed:
        if family in ('arrow', 'unknown'):
            continue
        if _STRAY_LEADING_MARKER.match(text):
            violations.append((lineno, 'R10', f"double marker: node text begins with stray glyph '{text[0]}'"))

    # R11: block-mode line wrap — narrow-viewport soft-wrap defect (user
    # screenshot, 2026-07-22). Block mode (fenced) only; inline mode is
    # GitHub-rendered markdown and wraps itself (SKILL.md `## Spacing`).
    # (i) any physical line >max_width chars is flagged (phone-portrait monospace
    # budget, configurable via width knob); (ii) a hand-wrapped continuation line's leading whitespace
    # must be IDENTICAL to its owning marker line's indent — no hanging
    # indent, no marker glyph (user spec, verbatim).
    if is_block_mode:
        max_width = resolve_width(width)
        for merged_lineno, raw_line, is_continuation, marker_indent in raw_line_info:
            if len(raw_line) > max_width:
                violations.append((merged_lineno, 'R11', f"line exceeds {max_width} chars ({len(raw_line)})"))
            if is_continuation:
                cont_indent = len(raw_line) - len(raw_line.lstrip(' '))
                if cont_indent != marker_indent:
                    violations.append((merged_lineno, 'R11', f"continuation indent ({cont_indent}) != node indent ({marker_indent})"))

    # R12: connective-clause check — a node's text must NOT contain a subordinate
    # "because", "since", or "so that" clause that joins two independent facts.
    # Exception: short quoted fragments (like '"failed because the cache was cold"').
    for lineno, _depth, family, text, _line in parsed:
        if family == 'arrow':
            continue # arrows exempt

        # Strip surrounding ** if present
        t = text
        if t.startswith('**') and t.endswith('**'):
            t = t[2:-2]

        # Find connective words NOT inside quotes
        # Strategy: remove all quoted spans, then check for connective words
        t_no_quotes = re.sub(r'"[^"]*"', ' ', t)
        # An apostrophe inside a word ("don't") opens or closes no quote
        t_no_quotes = re.sub(r"(?<!\w)'[^']*'(?!\w)", ' ', t_no_quotes)

        # Check for connective words: "because", "since", "so that"
        # These should be word-bounded to avoid matching inside longer words
        if re.search(r'\bbecause\b|\bsince\b|\bso that\b', t_no_quotes, re.IGNORECASE):
            violations.append((lineno, 'R12', "text contains a subordinate clause ('because', 'since', 'so that') joining independent facts — nest the consequent as a child"))

    # R13: concept-attribute duplication check — a concept (dash-family node) must
    # NOT duplicate an attribute (▸-child) heading. Concepts CAN duplicate other
    # concepts or enumerators.
    for i, (lineno, depth, family, text, _line) in enumerate(parsed):
        if depth != 0 or family != 'dash':
            continue # only check top-level concepts

        # Get the concept text (strip ** if present)
        concept_text = text
        if concept_text.startswith('**') and concept_text.endswith('**'):
            concept_text = concept_text[2:-2]

        # Find all immediate ▸ (attribute) children of this concept
        concept_end = i + 1
        while concept_end < len(parsed):
            next_lineno, next_depth, next_family, _, _ = parsed[concept_end]
            if next_depth == 0:
                break # new top-level concept
            concept_end += 1

        # Check all attributes at depth 1 within this concept
        for j in range(i + 1, concept_end):
            child_lineno, child_depth, child_family, child_text, _ = parsed[j]
            if child_depth == 1 and child_family == 'attr':
                # Get attribute text (strip ** if present)
                attr_text = child_text
                if attr_text.startswith('**') and attr_text.endswith('**'):
                    attr_text = attr_text[2:-2]

                # Check if concept text matches attribute text
                if concept_text == attr_text:
                    violations.append((child_lineno, 'R13', f"attribute text duplicates its parent concept text ('{concept_text}') — this is a flattening defect"))

    # R14: interrogative attribute check — an attribute (▸ node) must NOT be
    # interrogative (must not start with interrogative words like "What", "Why",
    # "How", "When", "Where", "Which", "Who").
    interrogatives = r'\b(What|Why|How|When|Where|Which|Who)\b'
    for lineno, _depth, family, text, _line in parsed:
        if family != 'attr':
            continue # only check attributes

        # Get attribute text (strip ** if present)
        attr_text = text
        if attr_text.startswith('**') and attr_text.endswith('**'):
            attr_text = attr_text[2:-2]

        # Check if text starts with an interrogative word
        if re.match(interrogatives, attr_text):
            violations.append((lineno, 'R14', f"attribute '{attr_text}' is interrogative (starts with a question word) — use a descriptive property name instead"))

    # R15: concept count-word prefix check — a concept (dash-family node) must NOT
    # start with a number or count-word (e.g., "Three findings", "5 decisions",
    # "One open question"). Count-words include: One, Two, Three, ..., Nine, Ten,
    # Multiple, Several, Few, Many, Some, etc.
    count_words_set = {
        'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten',
        'eleven', 'twelve', 'thirteen', 'fourteen', 'fifteen', 'sixteen', 'seventeen',
        'eighteen', 'nineteen', 'twenty',
        'multiple', 'several', 'few', 'many', 'some', 'various', 'numerous', 'countless'
    }
    for lineno, depth, family, text, _line in parsed:
        if depth != 0 or family != 'dash':
            continue # only check top-level concepts

        # Get concept text (strip ** if present)
        concept_text = text
        if concept_text.startswith('**') and concept_text.endswith('**'):
            concept_text = concept_text[2:-2]

        # Check if text starts with a digit or count-word
        # First, check for leading digit
        if re.match(r'^\d+', concept_text):
            violations.append((lineno, 'R15', f"concept '{concept_text}' starts with a number — remove the count and keep only the noun"))

        # Next, check for leading count-word (case-insensitive, word-bounded)
        first_word = concept_text.split()[0].lower() if concept_text.split() else ''
        if first_word in count_words_set:
            violations.append((lineno, 'R15', f"concept '{concept_text}' starts with a count-word ('{first_word}') — remove the count and keep only the noun"))

    # R16: depth-indent rule — an enumerator (uroman, ualpha, lroman, lalpha) or
    # arrow/explanation (arrow) child must be nested strictly deeper than its attribute
    # parent. For any such node, find the nearest preceding node at lower-or-equal depth
    # that is an attribute (attr) family — that attribute MUST be at strictly lower depth
    # than the enumerator/arrow node. If the nearest ancestor is an attribute at the same
    # depth, report R16.
    for i, (lineno, depth, family, _text, _line) in enumerate(parsed):
        if family not in ('uroman', 'ualpha', 'lroman', 'lalpha', 'arrow'):
            continue # only check enumerator and arrow families

        # Find the nearest preceding node at depth <= current depth
        nearest_lower_ancestor = None
        nearest_lower_ancestor_depth = None
        nearest_lower_ancestor_family = None
        for j in range(i - 1, -1, -1):
            prev_lineno, prev_depth, prev_family, _, _ = parsed[j]
            if prev_depth <= depth:
                nearest_lower_ancestor = prev_lineno
                nearest_lower_ancestor_depth = prev_depth
                nearest_lower_ancestor_family = prev_family
                break

        # If the nearest ancestor at lower-or-equal depth is an attribute at the same depth,
        # report R16 (enumerator/arrow must be deeper than its attribute parent)
        if (nearest_lower_ancestor_family == 'attr' and
            nearest_lower_ancestor_depth == depth):
            violations.append((lineno, 'R16',
                f"enumerator/arrow must be nested strictly deeper than its attribute parent (both at depth {depth})"))

    return violations


def lint_advisories(text: str, width: Optional[str] = None) -> List[Violation]:
    """
    Return advisory findings for an outline text. Advisories never count as
    violations: lint_text/lint_file never return them and they never change
    the CLI exit code.

    R17 (issue #9): an explanation leaf with 2+ commas. Applies to family
    'arrow' only. Responsive mode is covered too: extract_outline_from_text
    rewrites its glyph-free explanation leaves to '↪ ', so they parse as
    'arrow' as well.

    Unlike lint_text, which only reads the FIRST fenced block, this checks
    EVERY fenced block in `text` (each parsed the same way lint_text parses
    one outline), so a document whose first fence is a shell snippet still
    gets its outlines checked. Line numbers are merged-line indexes within
    their block, as in lint_text; with fences present each message names its
    1-based fence number.

    Args:
        text: outline text to check
        width: accepted for signature parity with lint_text; unused

    Returns:
        list of (lineno, rule_id, message) advisories
    """
    text = _plain_newlines(text)
    fences = [m.group(0) for m in re.finditer(
        r'^(`{3,}|~{3,})[^\n]*\n.*?^\1[`~]*[ \t]*$', text, re.MULTILINE | re.DOTALL)]
    blocks = [(f"fence {k}: ", body) for k, body in enumerate(fences, 1)] or [('', text)]

    advisories: List[Violation] = []
    for prefix, block in blocks:
        result = _parse_outline(block)
        if result is None:
            continue
        parsed, _raw_line_info, _is_block_mode = result
        for i, (lineno, depth, family, node_text, _line) in enumerate(parsed):
            if family != 'arrow':
                continue
            is_leaf = not (i + 1 < len(parsed) and parsed[i + 1][1] > depth)
            if not is_leaf:
                continue
            reason = r17_comma_chain(node_text)
            if reason is not None:
                advisories.append((lineno, 'R17', prefix + reason))
    return advisories


def lint_file(path: str, width: Optional[str] = None) -> List[Violation]:
    """Lint a file and return list of violations.

    Args:
        path: file path to lint
        width: optional R11 line-width budget (int, str "N", or "auto");
               None → use env STRUCTURED_GIST_WIDTH or default 64

    Returns:
        list of (lineno, rule_id, message) violations
    """
    try:
        with open(path, 'r', encoding='utf-8') as f:
            text = f.read()
        return lint_text(text, width=width)
    except Exception as e:
        return [(0, 'IO', f"failed to read file: {e}")]


def _print_advisory_lines(advisories: List[Violation]) -> None:
    """Print advisories as ' line N [R17] (advisory): msg', in fence order."""
    for lineno, rule, msg in advisories:
        print(f" line {lineno} [{rule}] (advisory): {msg}")


def main():
    """CLI entry point."""
    import argparse

    parser = argparse.ArgumentParser(
        description='Deterministic linter for structured-gist outline format'
    )
    parser.add_argument(
        'files',
        nargs='*',
        help='Files to lint (if none, read from stdin)'
    )
    parser.add_argument(
        '--width',
        type=str,
        default=None,
        help=('R11 line-width budget: integer N (used as given), or "auto" '
              '(terminal columns - 8, clamped to 32..120; 64 when no terminal '
              'width is known). Omitted: env STRUCTURED_GIST_WIDTH, else 64')
    )
    parser.add_argument(
        '--advisory',
        action='store_true',
        help=('Also print advisory findings (R17) after the violations. '
              'Advisories never change the exit code')
    )

    args = parser.parse_args()

    if not args.files:
        # Read from stdin
        text = sys.stdin.read()
        violations = lint_text(text, width=args.width)
        for lineno, rule, msg in sorted(violations, key=lambda x: x[0]):
            print(f" line {lineno} [{rule}]: {msg}")
        print(f"structured-gist-lint: {'PASS' if not violations else 'FAIL'} ({len(violations)} violations)")
        if args.advisory:
            advisories = lint_advisories(text, width=args.width)
            _print_advisory_lines(advisories)
            print(f"structured-gist-lint: {len(advisories)} advisories")
        sys.exit(0 if not violations else 1)

    # Lint files
    all_violations = {}
    all_advisories = []
    for filepath in args.files:
        violations = lint_file(filepath, width=args.width)
        all_violations[filepath] = violations
        for lineno, rule, msg in sorted(violations, key=lambda x: x[0]):
            print(f" line {lineno} [{rule}]: {msg}")
        status = 'PASS' if not violations else 'FAIL'
        print(f"structured-gist-lint {filepath}: {status} ({len(violations)} violations)")
        if args.advisory:
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    advisories = lint_advisories(f.read(), width=args.width)
            except Exception:
                advisories = [] # read failure already reported as an IO violation
            _print_advisory_lines(advisories)
            all_advisories.extend(advisories)

    if args.advisory:
        print(f"structured-gist-lint: {len(all_advisories)} advisories")

    # Exit with success only if all files are clean
    has_violations = any(all_violations.values())
    sys.exit(1 if has_violations else 0)


if __name__ == '__main__':
    main()
