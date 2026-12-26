import contextlib
import http.client
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import zenodo_deposit as zd  # noqa: E402
from tools.check_zenodo_concept import CONCEPT_DOI, CONCEPT_RECID  # noqa: E402

PARENT = {"id": 23910305, "metadata": {"version": "0.10.0"}, "conceptrecid": CONCEPT_RECID, "conceptdoi": CONCEPT_DOI}
STRAY = {"id": 5, "metadata": {"version": "0.11.0"}, "conceptrecid": "999", "conceptdoi": "10.5281/zenodo.999"}
DRAFT_URL = "https://zenodo.org/api/deposit/depositions/777"


def fetch_for(concept_hits, repo_hits=()):
    def fetch(params):
        if params.get("page", 1) > 1:
            return []
        return list(concept_hits) if params["q"].startswith("conceptrecid:") else list(repo_hits)
    return fetch


class FakeApi:
    """Records every call; answers like Zenodo's deposit API."""

    def __init__(self, token, conceptrecid=CONCEPT_RECID, publish_conceptdoi=CONCEPT_DOI):
        self.token, self.calls = token, []
        self.conceptrecid, self.publish_conceptdoi = conceptrecid, publish_conceptdoi

    def call(self, method, url, body=None, raw=False):
        self.calls.append((method, url, None if raw else body))
        if url.endswith("/actions/newversion"):
            return {"links": {"latest_draft": DRAFT_URL}}
        if method == "GET" and url == DRAFT_URL:
            return {"id": 777, "conceptrecid": self.conceptrecid,
                    "files": [{"id": "old", "filename": "structured_gist-0.10.0.tar.gz"}],
                    "links": {"bucket": "https://zenodo.org/api/files/bucket-777"}}
        if url.endswith("/actions/publish"):
            return {"id": 778, "conceptdoi": self.publish_conceptdoi, "links": {"record_html": "https://zenodo.org/records/778"}}
        return {}


class Workspace:
    def __init__(self, version="0.11.0", files=("structured_gist-0.11.0-py3-none-any.whl", "structured_gist-0.11.0.tar.gz")):
        self.tmp = tempfile.TemporaryDirectory()
        unittest.addModuleCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.dist = root / "dist"
        self.dist.mkdir()
        for name in files:
            (self.dist / name).write_bytes(b"x" * 10)
        self.zj = root / ".zenodo.json"
        self.zj.write_text(json.dumps({"title": "structured-gist", "version": version, "license": "apache-2.0",
                                       "creators": [{"name": "Mattioli, Dominik O."}], "description": "<p>d</p>"}))

    def argv(self, version="v0.11.0"):
        return [version, "--dist", str(self.dist), "--zenodo-json", str(self.zj)]


def run(argv, fetch, api_holder, env):
    out, err = io.StringIO(), io.StringIO()

    def factory(token):
        api_holder.append(FakeApi(token))
        return api_holder[-1]
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = zd.main(argv, api_factory=factory, fetch=fetch, env=env)
    return rc, out.getvalue(), err.getvalue()


class ZenodoDepositTests(unittest.TestCase):
    def test_help_runs_outside_repo_without_pythonpath(self):
        env = os.environ.copy()
        env.pop("PYTHONPATH", None)
        with tempfile.TemporaryDirectory() as cwd:
            result = subprocess.run(
                [sys.executable, str(Path(zd.__file__).resolve()), "--help"],
                cwd=cwd,
                env=env,
                capture_output=True,
                text=True,
            )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("usage", result.stdout)

    def test_publishes_new_version_with_built_files_and_metadata(self):
        ws, apis = Workspace(), []
        rc, out, _ = run(ws.argv(), fetch_for([PARENT]), apis, {"ZENODO_TOKEN": "t"})
        self.assertEqual(rc, 0, out)
        methods = [(m, u.rsplit("/", 1)[-1]) for m, u, _ in apis[0].calls]
        self.assertEqual(methods[0], ("POST", "newversion"))
        self.assertIn(("DELETE", "old"), methods)
        self.assertIn(("PUT", "structured_gist-0.11.0-py3-none-any.whl"), methods)
        self.assertIn(("PUT", "structured_gist-0.11.0.tar.gz"), methods)
        meta_put = [b for m, u, b in apis[0].calls if m == "PUT" and u == DRAFT_URL][0]
        self.assertEqual(meta_put["metadata"]["version"], "0.11.0")
        self.assertEqual(meta_put["metadata"]["upload_type"], "software")
        self.assertEqual(methods[-1], ("POST", "publish"))
        self.assertIn("published 0.11.0", out)

    def test_existing_record_is_a_noop(self):
        ws, apis = Workspace(), []
        done = {**PARENT, "metadata": {"version": "0.11.0"}}
        rc, _, _ = run(ws.argv(), fetch_for([done]), apis, {"ZENODO_TOKEN": "t"})
        self.assertEqual((rc, apis), (0, []))

    def test_stray_record_refuses(self):
        ws, apis = Workspace(), []
        rc, _, err = run(ws.argv(), fetch_for([PARENT], [STRAY]), apis, {"ZENODO_TOKEN": "t"})
        self.assertEqual((rc, apis), (1, []))
        self.assertIn("FAIL", err)

    def test_missing_token_refuses_without_api_calls(self):
        ws, apis = Workspace(), []
        rc, _, err = run(ws.argv(), fetch_for([PARENT]), apis, {})
        self.assertEqual((rc, apis), (1, []))
        self.assertIn("ZENODO_TOKEN", err)

    def test_version_mismatch_refuses_before_newversion(self):
        ws, apis = Workspace(version="0.10.9"), []
        rc, _, err = run(ws.argv(), fetch_for([PARENT]), apis, {"ZENODO_TOKEN": "t"})
        self.assertEqual(rc, 1)
        self.assertEqual(apis[0].calls, [])
        self.assertIn("does not match", err)

    def test_empty_dist_refuses(self):
        ws, apis = Workspace(files=()), []
        rc, _, err = run(ws.argv(), fetch_for([PARENT]), apis, {"ZENODO_TOKEN": "t"})
        self.assertEqual(rc, 1)
        self.assertIn("no wheel or sdist", err)

    def test_draft_under_other_concept_refuses_before_publish(self):
        ws = Workspace()
        api = FakeApi("t", conceptrecid="999")
        with self.assertRaises(RuntimeError):
            zd.deposit("0.11.0", ws.dist, ws.zj, api, fetch_for([PARENT]), log=lambda *_: None)
        self.assertFalse(any(u.endswith("publish") for _, u, _ in api.calls))

    def test_api_error_is_a_failure_not_a_crash(self):
        ws, apis = Workspace(), []

        class Boom(FakeApi):
            def call(self, method, url, body=None, raw=False):
                raise RuntimeError("POST newversion -> HTTP 403: forbidden")
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            rc = zd.main(ws.argv(), api_factory=Boom, fetch=fetch_for([PARENT]), env={"ZENODO_TOKEN": "t"})
        self.assertEqual(rc, 1)

    def failing_run(self, fail_on, error):
        """Run main with an API that raises `error` at the call whose URL ends in `fail_on`."""
        ws, apis = Workspace(), []

        class Failing(FakeApi):
            def call(self, method, url, body=None, raw=False):
                result = super().call(method, url, body, raw)
                if url.endswith(fail_on):
                    raise error
                return result

        def factory(token):
            apis.append(Failing(token))
            return apis[-1]
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = zd.main(ws.argv(), api_factory=factory, fetch=fetch_for([PARENT]), env={"ZENODO_TOKEN": "s3cret-token"})
        self.assertNotIn("s3cret-token", out.getvalue() + err.getvalue())
        return rc, err.getvalue(), [u.rsplit("/", 1)[-1] for _, u, _ in apis[0].calls]

    def test_error_before_publish_names_the_draft_and_never_publishes(self):
        for error in (RuntimeError("PUT bucket -> HTTP 500: oops"), http.client.IncompleteRead(b""), KeyError("x")):
            with self.subTest(error=error):
                rc, err, calls = self.failing_run("0.11.0.tar.gz", error)
                self.assertEqual(rc, 1)
                self.assertNotIn("publish", calls)
                self.assertIn("Nothing was published", err)
                self.assertIn(DRAFT_URL, err)

    def test_error_during_publish_does_not_claim_nothing_was_published(self):
        rc, err, calls = self.failing_run("/actions/publish", TimeoutError("timed out"))
        self.assertEqual((rc, calls.count("publish")), (1, 1))
        self.assertIn("the DOI may exist", err)
        self.assertNotIn("Nothing was published", err)

    def test_error_text_from_the_api_is_masked(self):
        rc, err, _ = self.failing_run("newversion", RuntimeError("HTTP 401: bad token s3cret-token"))
        self.assertEqual(rc, 1)
        self.assertIn("bad token ***", err)

    def test_token_across_the_cut_of_a_long_error_body_is_masked_whole(self):
        ws, err, token = Workspace(), io.StringIO(), "s3cret-token"

        def urlopen(req, timeout):
            body = b"x" * (300 - len(token) // 2) + token.encode()
            raise urllib.error.HTTPError(req.full_url, 401, "Unauthorized", {}, io.BytesIO(body))
        with mock.patch("urllib.request.urlopen", urlopen), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            rc = zd.main(ws.argv(), fetch=fetch_for([PARENT]), env={"ZENODO_TOKEN": token})
        self.assertEqual(rc, 1)
        self.assertIn("xxx***", err.getvalue())
        self.assertNotIn(token[:4], err.getvalue())

    def test_new_version_without_a_usable_reply_says_a_draft_may_exist(self):
        rc, err, calls = self.failing_run("newversion", TimeoutError("timed out"))
        self.assertEqual((rc, calls), (1, ["newversion"]))
        self.assertIn("may exist on Zenodo", err)

        class NoLinks(FakeApi):
            def call(self, method, url, body=None, raw=False):
                return {}
        ws = Workspace()
        with self.assertRaisesRegex(RuntimeError, "record 23910305 may exist on Zenodo"):
            zd.deposit("0.11.0", ws.dist, ws.zj, NoLinks("t"), fetch_for([PARENT]), log=lambda *_: None)

    def test_unreadable_record_list_refuses_without_api_calls(self):
        def ignores_page(params):
            return [PARENT]
        ws, apis = Workspace(), []
        rc, _, err = run(ws.argv(), ignores_page, apis, {"ZENODO_TOKEN": "t"})
        self.assertEqual((rc, apis), (1, []))
        self.assertIn("may be incomplete", err)

    def test_token_with_trailing_newline_is_stripped_and_never_printed(self):
        ws, seen = Workspace(), []

        def urlopen(req, timeout):
            seen.append(req.get_header("Authorization"))
            conn = http.client.HTTPConnection("localhost")  # never connects; checks headers like a real request
            conn.putrequest("GET", "/", skip_host=True)
            conn.putheader("Authorization", seen[-1])
            raise OSError("no network in tests")
        out, err = io.StringIO(), io.StringIO()
        with mock.patch("urllib.request.urlopen", urlopen), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = zd.main(ws.argv(), fetch=fetch_for([PARENT]), env={"ZENODO_TOKEN": "s3cret-token\n"})
        self.assertEqual((rc, seen), (1, ["Bearer s3cret-token"]))
        self.assertNotIn("s3cret-token", out.getvalue() + err.getvalue())

    def test_blank_or_broken_token_refuses_without_api_calls(self):
        for token in ("  \n", "s3cret-token\ns3cret-token"):
            with self.subTest(token=token):
                ws, apis = Workspace(), []
                rc, out, err = run(ws.argv(), fetch_for([PARENT]), apis, {"ZENODO_TOKEN": token})
                self.assertEqual((rc, apis), (1, []))
                self.assertIn("ZENODO_TOKEN", err)
                self.assertNotIn("s3cret-token", out + err)

    def test_failed_pre_check_refuses_without_a_traceback(self):
        def offline(params):
            raise OSError("offline")
        ws, apis = Workspace(), []
        rc, _, err = run(ws.argv(), offline, apis, {"ZENODO_TOKEN": "t"})
        self.assertEqual((rc, apis), (1, []))
        self.assertIn("FAIL: Zenodo pre-check failed", err)

    def test_parent_under_other_concept_refuses_before_newversion(self):
        ws, apis = Workspace(), []
        other = {**STRAY, "metadata": {"version": "0.1.0"}}
        rc, _, err = run(ws.argv(), fetch_for([other]), apis, {"ZENODO_TOKEN": "t"})
        self.assertEqual((rc, apis[0].calls), (1, []))
        self.assertIn("sits under concept 10.5281/zenodo.999", err)

    def test_leftover_file_of_another_version_refuses_before_newversion(self):
        ws, apis = Workspace(files=("structured_gist-0.10.0.tar.gz", "structured_gist-0.11.0.tar.gz")), []
        rc, _, err = run(ws.argv(), fetch_for([PARENT]), apis, {"ZENODO_TOKEN": "t"})
        self.assertEqual((rc, apis[0].calls), (1, []))
        self.assertIn("structured_gist-0.10.0.tar.gz", err)
        self.assertNotIn("structured_gist-0.11.0.tar.gz", err)

    def test_file_names_and_metadata_match_the_tag_in_any_spelling(self):
        for tag, built in (("0.5.0b2", "0.5.0b2"), ("0.5.0-beta.2", "0.5.0b2"), ("0.5.0-BETA2", "0.5.0b2"),
                           ("0.13.0-beta", "0.13.0b0"), ("0.12.0-post1", "0.12.0.post1")):
            with self.subTest(tag=tag):
                ws = Workspace(version=built, files=(f"structured_gist-{built}-py3-none-any.whl", f"structured_gist-{built}.tar.gz"))
                self.assertEqual(len(zd.release_files(ws.dist, tag)), 2)
                self.assertEqual(zd.load_metadata(ws.zj, tag)["version"], built)

if __name__ == "__main__":
    unittest.main()
