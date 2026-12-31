#!/usr/bin/env python3
"""
Pytest tests for the qualifier-drop check (source text vs. outline).
"""

import re
import subprocess
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
from lint_outline import lint_file
from qualifier_check import ABSENT, DROPPED, KEPT, check_text

_TESTS = Path(__file__).parent
_FIXTURES = _TESTS / 'fixtures' / 'qualifier'


def _outcomes(source, *rungs):
    """Outcomes for an outline given as body lines, 4 spaces per rung."""
    return [f.outcome for f in check_text(source, _fenced(*rungs))]


def _fenced(*rungs):
    return '```text\n' + '\n'.join(rungs) + '\n```\n'


def _cli(*args):
    return subprocess.run([sys.executable, str(_TESTS / 'qualifier_check.py'), *map(str, args)],
                          capture_output=True, text=True)


class TestDropped:
    """The outline states the claim and the qualifier is gone."""

    @pytest.mark.parametrize('source, rungs', [
        ('Deploys do not run on Friday.', ['- Deploys run on Friday']),
        ("Deploys don't run on Friday.", ['- Deploys', '    a. run on Friday']),
        ('Backups are never encrypted.', ['- Backups', '    a. encrypted']),
        ('No restarts happen on Friday.', ['- Restarts happen on Friday']),
        ('The worker cannot read secrets.', ['- Worker', '    a. can read secrets']),
        ('The worker can not read secrets.', ['- Worker reads secrets']),
        ('The job runs without network access.', ['- Job', '    a. runs with network access']),
        ('Only admins can delete repositories.', ['- Admins', '    a. can delete repositories']),
        ('Deletion is for admins only.', ['- Deletion', '    a. for admins']),
        ('The flag applies solely to staging.', ['- Flag', '    a. applies to staging']),
        ('Tokens are issued exclusively by the auth service.',
         ['- Tokens', '    a. issued by the auth service']),
        ('The migration may lose rows.', ['- Migration', '    a. loses rows']),
        ('The vendor might raise prices in spring.', ['- Vendor', '    a. raises prices in spring']),
        ('Deploys run nightly unless the freeze flag is set.', ['- Deploys', '    a. run nightly']),
        ('Unless the freeze flag is set, deploys run nightly.', ['- Deploys run nightly']),
        ('All services restart except billing.', ['- All services restart']),
        ('The quota covers all teams excluding contractors.', ['- Quota', '    a. covers all teams']),
        ('The policy covers all repositories other than archives.',
         ['- Policy', '    a. covers all repositories']),
    ])
    def test_each_class(self, source, rungs):
        assert _outcomes(source, *rungs) == [DROPPED]

    def test_negation_elsewhere_does_not_hide_the_drop(self):
        assert _outcomes('Deploys do not run on Friday.',
                         '- Deploys', '    I. run on Friday', '    II. not reviewed on Monday',
                         '- Rollbacks', '    a. do not need approval') == [DROPPED]

    def test_neither_nor_names_the_half_that_lost_it(self):
        found = check_text('Neither the API nor the worker retries requests.',
                           _fenced('- API retries requests'))
        assert [(f.qualifier, f.outcome) for f in found] == [('neither', DROPPED), ('nor', ABSENT)]

    def test_denied_cause_moved_under_a_cause_label(self):
        assert _outcomes('Timeouts are not a cause of the outage.',
                         '- Outage', '    ▸ Causes', '        a. timeouts') == [DROPPED]

    def test_double_negation_that_lost_one_half(self):
        assert _outcomes('The API is not unavailable.', '- API unavailable') == [DROPPED]

    def test_code_span_words_align(self):
        assert _outcomes('Do not use `--no-verify` on main.',
                         '- Commit rules', '    a. use `--no-verify` on main') == [DROPPED]

    def test_number_after_no_is_a_count(self):
        assert _outcomes('No 401 errors were seen.', '- 401 errors seen') == [DROPPED]

    def test_dropped_unless_beside_a_kept_not(self):
        """The claim's own "not" is no sign that the exception survived."""
        source = 'Do not restart the primary unless both replicas are healthy.'
        assert _outcomes(source, '- Restart', '    a. do not restart the primary') == [KEPT, DROPPED]
        assert _outcomes(source, '- Restart', '    a. do not restart the primary',
                         '        ↪ unless both replicas are healthy') == [KEPT, KEPT]

    def test_long_attribute_states_a_claim(self):
        assert _outcomes('Backups are not encrypted at rest.', '- Storage',
                         '    ▸ Backups encrypted at rest') == [DROPPED]

    def test_finding_carries_position_and_both_texts(self):
        source = 'Rollbacks are manual.\n\nThe nightly job\ndoes not touch backups.\n'
        [finding] = check_text(source, _fenced('- Nightly job', '    a. touches backups'))
        assert finding == (DROPPED, 'negation', 'not', 4,
                           'The nightly job does not touch backups', 'touches backups')


class TestKept:
    """The class survives in a place that still governs the claim."""

    @pytest.mark.parametrize('source, rungs', [
        # the node itself, straight and curly apostrophe
        ('Deploys don\u2019t run on Friday.', ["- Deploys don't run on Friday"]),
        ("Deploys don't run on Friday.", ['- Deploys don\u2019t run on Friday']),
        # the attached explanation
        ('Deploys do not run on Friday.',
         ['- Deploys', '    a. run on Friday', '        ↪ not allowed']),
        # an ancestor
        ('Only admins can delete repositories.', ['- Admins only', '    a. can delete repositories']),
        ('Deploys do not run on Friday.', ['- Friday', '    ▸ Deploys', '        ↪ none']),
        # a Certainty branch
        ('The migration may lose rows.',
         ['- Migration', '    a. loses rows', '    ▸ Certainty', '        ↪ possible']),
        # another word of the same class
        ('The migration may lose rows.', ['- Migration', '    a. could lose rows']),
        ('All services restart except billing.',
         ['- Services restart', '    ↪ billing is exempt']),
        # a negative prefix instead of "not", in both directions
        ('The API is not available.', ['- API unavailable']),
        ('The API is not unavailable.', ['- API available']),
        ('Billing has not started yet.', ['- Billing starts next week']),
    ])
    def test_allowed_places_and_wordings(self, source, rungs):
        assert _outcomes(source, *rungs) == [KEPT]

    @pytest.mark.parametrize('rungs', [
        ['- Restart the primary only if both replicas are healthy'],
        ['- Restart the primary once both replicas are healthy'],
        ['- Restart the primary', '    a. only if both replicas are healthy'],
    ])
    def test_not_unless_may_become_only_if(self, rungs):
        source = 'Do not restart the primary unless both replicas are healthy.'
        assert DROPPED not in _outcomes(source, *rungs)

    def test_only_if_without_a_condition_in_the_source_is_still_a_drop(self):
        assert _outcomes('Do not restart the primary.', '- Restart the primary once') == [DROPPED]

    def test_wrapped_block_line_is_read_as_one_node(self):
        assert _outcomes('The nightly job does not touch the encrypted backups in cold storage.',
                         '- Nightly job',
                         '    ↪ the job that runs every night at two in the morning does',
                         '    not touch the encrypted backups in cold storage') == [KEPT]

    def test_responsive_outline(self):
        source = 'Deploys do not run on Friday.'
        assert [f.outcome for f in check_text(source, '- Deploys\n  1. do not run on Friday\n')] == [KEPT]
        assert [f.outcome for f in check_text(source, '- Deploys\n  1. run on Friday\n')] == [DROPPED]

    def test_every_fence_is_read(self):
        outline = _fenced('- Rollbacks', '    a. manual') + '\nMore:\n\n' + _fenced('- Deploys run on Friday')
        assert [f.outcome for f in check_text('Deploys do not run on Friday.', outline)] == [DROPPED]


class TestThresholds:
    """One case on each side of every limit, so that a changed limit shows up here."""

    @pytest.mark.parametrize('source, rungs, outcome', [
        # two of three words state the claim, one of two in the clause does not
        ('The nightly job does not touch backups.', ['- Job touches files'], ABSENT),
        ('The nightly job does not touch backups.', ['- Job touches backups'], DROPPED),
        # a two-word claim needs an outline clause made of the source's words
        ('Rollbacks are not automatic.', ['- Automatic rollbacks'], DROPPED),
        ('Rollbacks are not automatic.', ['- Automatic rollbacks page staff'], ABSENT),
        # an opening label of up to three words names the topic, a longer one does not
        ('The billing export service does not encrypt archives.',
         ['- Billing export service: encrypts archives'], DROPPED),
        ('The billing export service does not encrypt archives.',
         ['- New billing export service launched today: encrypts archives'], ABSENT),
        # a node that shares one word of five says nothing about the claim
        ('The nightly job does not touch encrypted backups.', ['- Backups never leave site'], ABSENT),
        # half of the outline clause must come from the source sentence
        ('Deploys do not run on Friday.', ['- Deploys run Friday evening'], DROPPED),
        ('Deploys do not run on Friday.',
         ['- Deploys run Friday alongside database maintenance invoices audits'], ABSENT),
        # half of the negated words must stand in the clause itself
        ('Deploys do not run on Friday night.', ['- Deploys', '    a. run Friday'], DROPPED),
        ('The job does not copy encrypted archive files offsite.',
         ['- Encrypted archive files job', '    a. copies'], ABSENT),
        # the only shared word is the negated one, behind a prefix
        ('The API is not available.', ['- Unavailable'], KEPT),
    ])
    def test_limits(self, source, rungs, outcome):
        assert _outcomes(source, *rungs) == [outcome]


class TestSpeed:
    def test_long_input_stays_fast(self):
        """Time must not grow with claims times nodes times source clauses."""
        source = ' '.join(f'Host h{i} does not serve zone z{i}.' for i in range(400))
        outline = _fenced('- Hosts', *(f'    a. h{i} serves zone z{i}' for i in range(400)))
        start = time.process_time()
        found = check_text(source, outline)
        assert len(found) == 400 and time.process_time() - start < 20

    @pytest.mark.parametrize('words', ['not ', 'not alpha '])
    def test_run_on_text_stays_fast(self, words):
        source = words * 4000 + 'end.'
        start = time.process_time()
        check_text(source, '- alpha end')
        assert time.process_time() - start < 30


class TestAbsent:
    """Leaving a claim out is a choice of the writer, not a lost qualifier."""

    def test_claim_left_out(self):
        assert _outcomes('The cache is not shared.', '- Deploy target', '    a. three regions') == [ABSENT]

    def test_source_line_with_the_same_words_does_not_excuse_the_drop(self):
        source = 'Deploys do not run on Friday. Once, deploys run on Friday.'
        assert _outcomes(source, '- Deploys run on Friday') == [DROPPED]

    def test_unqualified_sibling_claim_is_not_blamed(self):
        assert _outcomes('Service A does not use Redis. Service B uses Redis.',
                         '- Service B', '    a. uses Redis') == [ABSENT]


class TestNotAQualifier:
    """Words that look like a qualifier and are none produce no finding at all."""

    @pytest.mark.parametrize('source, rungs', [
        ('The release ships in May 2026.', ['- Release ships in 2026']),
        ('May 2026 is the release month.', ['- Release month is 2026']),
        ('Step No. 3 restarts the server.', ['- Step 3 restarts server']),
        ('Step No 3 restarts the server.', ['- Step 3 restarts server']),
        ('No 3 is the fastest host.', ['- Host 3 fastest']),
        ('The tool not only lints outlines but also renders claim lists.',
         ['- Tool', '    a. lints outlines', '    b. renders claim lists']),
        ('Only two of the five alerts fired.', ['- Alerts', '    a. two of five fired']),
        ('Another notable mayor visited the nordic office.', ['- Mayor visited nordic office']),
        ('The no-op handler returns a read-only view.', ['- Handler returns a view']),
        ('Is the API not available?', ['- API available']),
    ])
    def test_no_finding(self, source, rungs):
        assert _outcomes(source, *rungs) == []

    def test_fenced_source_code_is_not_prose(self):
        assert _outcomes('Run this:\n\n```sh\n# do not run on Friday\n```\n', '- Run on Friday') == []


class TestKnownLimits:
    """Misses the check accepts to stay quiet. A change here is a change of behavior."""

    def test_qualifier_in_the_next_clause_of_the_same_leaf_counts(self):
        assert _outcomes('Deploys do not run on Friday.', '- Schedule',
                         '    ↪ deploys run on Friday; rollbacks do not need approval') == [KEPT]

    def test_antonym_without_a_negative_prefix_reads_as_absent(self):
        assert _outcomes('The flag is not enabled.', '- Flag', '    a. disabled') == [ABSENT]

    def test_irregular_verb_forms_do_not_align(self):
        assert _outcomes('The canary did not catch the regression.',
                         '- Canary', '    a. caught the regression') == [ABSENT]

    def test_short_attribute_label_states_no_claim(self):
        """A `▸` with one or two content words names a topic. A longer one is a claim."""
        assert _outcomes('Rollbacks are not automatic.', '- Policy', '    ▸ Automatic rollbacks',
                         '        ↪ see the calendar') == [ABSENT]
        assert _outcomes('Deploys do not run on Friday.', '- Policy', '    ▸ Deploys run on Friday',
                         '        ↪ see the calendar') == [DROPPED]


class TestFixturePair:
    def test_both_outlines_lint_clean(self):
        for name in ('good_qualifier.md', 'bad_qualifier.md'):
            assert lint_file(str(_FIXTURES / name)) == [], name

    def test_good_outline_keeps_all_five(self):
        run = _cli(_FIXTURES / 'source.md', _FIXTURES / 'good_qualifier.md')
        assert run.returncode == 0, run.stdout
        assert run.stdout == (
            'structured-gist-qualifiers: PASS (0 dropped, 5 kept, 0 claims absent)\n'
            '  PASS is not proof: in a test this check found 53 of 152 lost qualifiers\n')

    def test_bad_outline_reports_one_drop_per_class(self):
        run = _cli(_FIXTURES / 'source.md', _FIXTURES / 'bad_qualifier.md')
        assert run.returncode == 1
        assert re.findall(r'^ line (\d+) \[(\w+)\] dropped', run.stdout, re.M) == [
            ('3', 'negation'), ('5', 'restriction'), ('5', 'possibility'), ('8', 'exception')]
        assert 'FAIL (4 dropped, 1 kept, 0 claims absent)' in run.stdout
        assert 'PASS' not in run.stdout


class TestCli:
    def test_verbose_lists_kept_and_absent(self, tmp_path):
        (tmp_path / 's.md').write_text('Deploys do not run on Friday. The cache is not shared.')
        (tmp_path / 'o.md').write_text(_fenced('- Deploys', '    a. do not run on Friday'))
        run = _cli(tmp_path / 's.md', tmp_path / 'o.md', '--verbose')
        assert run.returncode == 0
        assert '[negation] kept' in run.stdout and '[negation] absent' in run.stdout

    def test_usage_error_exits_2(self):
        assert _cli(_FIXTURES / 'source.md').returncode == 2

    @pytest.mark.parametrize('source, outline, message', [
        (None, _fenced('- A'), 'cannot read'),
        (b'\xff\xfe\x00bad', _fenced('- A'), 'cannot read'),
        ('  \n', _fenced('- A'), 'holds no text'),
        ('Deploys do not run.', 'Deploys run.\n', 'holds no outline'),
    ])
    def test_unusable_input_exits_2_instead_of_passing(self, tmp_path, source, outline, message):
        if source is not None:
            data = source if isinstance(source, bytes) else source.encode('utf-8')
            (tmp_path / 's.md').write_bytes(data)
        (tmp_path / 'o.md').write_text(outline)
        run = _cli(tmp_path / 's.md', tmp_path / 'o.md')
        assert run.returncode == 2
        assert message in run.stderr

    def test_crlf_and_byte_order_mark(self, tmp_path):
        (tmp_path / 's.md').write_bytes('\ufeffDeploys do not run on Friday.\r\n'.encode('utf-8'))
        (tmp_path / 'o.md').write_bytes(
            ('\ufeff' + _fenced('- Deploys', '    a. run on Friday')).replace('\n', '\r\n').encode('utf-8'))
        assert _cli(tmp_path / 's.md', tmp_path / 'o.md').returncode == 1
