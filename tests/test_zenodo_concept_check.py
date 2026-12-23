import contextlib
import io
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import check_zenodo_concept as z  # noqa: E402

GOOD = {"id": 1, "metadata": {"version": "0.10.0"}, "conceptrecid": "22670068", "conceptdoi": z.CONCEPT_DOI}
STRAY = {"id": 23288172, "metadata": {"version": "0.11.0"}, "conceptrecid": "23286662",
         "conceptdoi": "10.5281/zenodo.23286662"}


def fake(concept_hits, repo_hits):
    def fetch(params):
        if params.get("page", 1) > 1:
            return []
        return concept_hits if params["q"].startswith("conceptrecid:") else repo_hits
    return fetch


def paged(total, cap=z.PAGE_SIZE):
    """A concept with versions 1.0.0, 1.1.0, ... on a server that sends at most `cap` records a page."""
    def fetch(params):
        if not params["q"].startswith("conceptrecid:"):
            return []
        size, page = min(cap, params["size"]), params.get("page", 1)
        return [{**GOOD, "id": n, "metadata": {"version": f"1.{n}.0"}}
                for n in range((page - 1) * size, min(page * size, total))]
    return fetch


def run(argv, fetch):
    sleeps = []
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        rc = z.main(argv, fetch=fetch, sleep=sleeps.append)
    return rc, sleeps


class ZenodoConceptCheckTests(unittest.TestCase):
    def test_concept_constants(self):
        self.assertEqual(z.CONCEPT_RECID, "22670068")
        self.assertEqual(z.CONCEPT_DOI, "10.5281/zenodo.22670068")

    def test_version_under_concept_passes(self):
        self.assertEqual(z.check_once("v0.10.0", fake([GOOD], []))[0], "ok")

    def test_version_on_a_later_page_is_found(self):
        for cap, page_2, page_3 in ((z.PAGE_SIZE, "1.30.0", "1.59.0"), (10, "1.15.0", "1.25.0")):
            with self.subTest(cap=cap):
                self.assertEqual(z.check_once(page_2, paged(60, cap))[0], "ok")
                self.assertEqual(z.check_once(page_3, paged(60, cap))[0], "ok")
                self.assertEqual(z.check_once("1.60.0", paged(60, cap))[0], "missing")

    def test_a_record_repeated_on_the_next_page_does_not_end_the_list(self):
        pages = [[{**GOOD, "id": n, "metadata": {"version": f"1.{n}.0"}} for n in ids] for ids in ([1, 2], [2, 3], [])]

        def shifted(params):
            return pages[params["page"] - 1] if "page" in params else []
        self.assertEqual(z.check_once("1.3.0", shifted)[0], "ok")
        self.assertEqual(z.check_once("1.4.0", shifted)[0], "missing")

    def test_a_list_that_cannot_be_read_to_its_end_is_never_missing(self):
        def ignores_page(params):
            return paged(25)({**params, "page": 1})

        for name, fetch in (("ignores page", ignores_page), ("never ends", paged(10 ** 6))):
            with self.subTest(name), self.assertRaisesRegex(RuntimeError, "may be incomplete"):
                z.check_once("9.9.9", fetch)

    def test_versions_are_compared_as_build_tools_spell_them(self):
        for tag, spelled in (("v0.13.0-beta", "0.13.0b0"), ("0.12.0-post1", "0.12.0.post1"), ("0.12.0-1", "0.12.0.post1"),
                             ("0.5.0-BETA.2", "0.5.0b2"), ("0.5.0-preview3", "0.5.0rc3"), ("1.0.0-rc.1-dev2", "1.0.0rc1.dev2"),
                             ("0.13.0", "0.13.0"), ("0.13.0-odd", "0.13.0-odd")):
            with self.subTest(tag):
                self.assertEqual(z.normal_version(tag), spelled)
                for on_zenodo, asked in ((spelled, tag), (tag, spelled)):
                    hits = [{**GOOD, "metadata": {"version": on_zenodo}}]
                    self.assertEqual(z.check_once(asked, fake(hits, []))[0], "ok")

    def test_stray_concept_fails_at_once(self):
        self.assertEqual(z.check_once("0.11.0", fake([GOOD], [STRAY]))[0], "stray")
        rc, sleeps = run(["0.11.0", "--attempts", "5"], fake([GOOD], [STRAY]))
        self.assertEqual((rc, sleeps), (1, []))

    def test_missing_retries_then_fails(self):
        rc, sleeps = run(["0.11.1", "--attempts", "3", "--interval", "7"], fake([GOOD], []))
        self.assertEqual((rc, sleeps), (1, [7.0, 7.0]))

    def test_api_error_never_passes(self):
        def boom(params):
            raise OSError("offline")
        self.assertEqual(run(["0.11.1", "--attempts", "2"], boom)[0], 1)


if __name__ == "__main__":
    unittest.main()
