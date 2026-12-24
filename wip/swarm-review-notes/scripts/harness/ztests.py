def sub(p, pairs):
    s=open(p,encoding="utf-8").read()
    for a,b in pairs:
        assert s.count(a)==1,(p,a,s.count(a)); s=s.replace(a,b)
    open(p,"w",encoding="utf-8").write(s)
sub("tests/test_zenodo_concept_check.py",[
('''        return concept_hits if params["q"].startswith("conceptrecid:") else repo_hits
''','''        if params.get("page", 1) > 1:
            return []
        return concept_hits if params["q"].startswith("conceptrecid:") else repo_hits
'''),
('''def run(argv, fetch):
''','''def paged(total, cap=z.PAGE_SIZE):
    """A concept with versions 1.0.0, 1.1.0, ... on a server that sends at most `cap` records a page."""
    def fetch(params):
        if not params["q"].startswith("conceptrecid:"):
            return []
        size, page = min(cap, params["size"]), params.get("page", 1)
        return [{**GOOD, "id": n, "metadata": {"version": f"1.{n}.0"}}
                for n in range((page - 1) * size, min(page * size, total))]
    return fetch


def run(argv, fetch):
'''),
('''        records = [{**GOOD, "id": n, "metadata": {"version": f"1.{n}.0"}} for n in range(60)]

        def paged(params):
            if not params["q"].startswith("conceptrecid:"):
                return []
            size, page = params["size"], params.get("page", 1)
            return records[(page - 1) * size:page * size]
        self.assertEqual(z.check_once("1.59.0", paged)[0], "ok")
        self.assertEqual(z.check_once("1.60.0", paged)[0], "missing")
''','''        for cap, page_2, page_3 in ((z.PAGE_SIZE, "1.30.0", "1.59.0"), (10, "1.15.0", "1.25.0")):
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
'''),
])
sub("tests/test_zenodo_deposit.py",[
("import unittest\nfrom pathlib","import unittest\nimport urllib.error\nfrom pathlib"),
('''        return list(concept_hits) if params["q"]''','''        if params.get("page", 1) > 1:
            return []
        return list(concept_hits) if params["q"]'''),
('''    def test_token_with_trailing_newline''','''    def test_token_across_the_cut_of_a_long_error_body_is_masked_whole(self):
        ws, err, token = Workspace(), io.StringIO(), "s3cret-token"

        def urlopen(req, timeout):
            body = b"x" * (300 - len(token) // 2) + token.encode()
            raise urllib.error.HTTPError(req.full_url, 401, "Unauthorized", {}, io.BytesIO(body))
        with mock.patch("urllib.request.urlopen", urlopen), \\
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

    def test_token_with_trailing_newline'''),
('''    def test_pre_release_file_names_match_the_tag(self):
        for tag in ("0.5.0b2", "0.5.0-beta.2", "0.5.0-BETA2"):
            with self.subTest(tag=tag):
                ws = Workspace(files=("structured_gist-0.5.0b2-py3-none-any.whl", "structured_gist-0.5.0b2.tar.gz"))
                self.assertEqual(len(zd.release_files(ws.dist, tag)), 2)

''','''    def test_file_names_and_metadata_match_the_tag_in_any_spelling(self):
        for tag, built in (("0.5.0b2", "0.5.0b2"), ("0.5.0-beta.2", "0.5.0b2"), ("0.5.0-BETA2", "0.5.0b2"),
                           ("0.13.0-beta", "0.13.0b0"), ("0.12.0-post1", "0.12.0.post1")):
            with self.subTest(tag=tag):
                ws = Workspace(version=built, files=(f"structured_gist-{built}-py3-none-any.whl", f"structured_gist-{built}.tar.gz"))
                self.assertEqual(len(zd.release_files(ws.dist, tag)), 2)
                self.assertEqual(zd.load_metadata(ws.zj, tag)["version"], built)

'''),
])
