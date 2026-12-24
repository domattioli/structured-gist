def sub(p, pairs):
    s=open(p,encoding="utf-8").read()
    for a,b in pairs:
        assert s.count(a)==1,(p,a,s.count(a)); s=s.replace(a,b)
    open(p,"w",encoding="utf-8").write(s)
sub("tools/check_zenodo_concept.py",[
("import json\nimport sys\n","import json\nimport re\nimport sys\n"),
('PAGE_SIZE = 25\n','PAGE_SIZE = 25\nMAX_PAGES = 100\n\n_PEP440 = re.compile(\n    r"(\\d+(?:\\.\\d+)*)"\n    r"(?:[-_.]?(alpha|a|beta|b|preview|pre|rc|c)[-_.]?(\\d*))?"\n    r"(?:-(\\d+)|[-_.]?(post|rev|r)[-_.]?(\\d*))?"\n    r"(?:[-_.]?(dev)[-_.]?(\\d*))?")\n_PRE = {"alpha": "a", "beta": "b", "c": "rc", "pre": "rc", "preview": "rc"}\n'),
('''def _version(hit: dict) -> str:
    return str(hit.get("metadata", {}).get("version", "")).strip().lstrip("v")
''','''def normal_version(version: str) -> str:
    """Spell a version the way build tools do (PEP 440): v0.13.0-beta -> 0.13.0b0,
    0.12.0-post1 -> 0.12.0.post1. Any other text comes back in lower case."""
    version = version.strip().lower().lstrip("v")
    m = _PEP440.fullmatch(version)
    if not m:
        return version
    release, pre, pre_n, bare_post, post, post_n, dev, dev_n = m.groups()
    if pre:
        release += f"{_PRE.get(pre, pre)}{int(pre_n or 0)}"
    if bare_post or post:
        release += f".post{int(bare_post or post_n or 0)}"
    if dev:
        release += f".dev{int(dev_n or 0)}"
    return release


def _version(hit: dict) -> str:
    return normal_version(str(hit.get("metadata", {}).get("version", "")))
'''),
('''    """Yield every record under the concept. One page is not enough: a version missed on
    page 2 looks "missing", and the deposit tool would then publish it a second time."""
    page = 1
    while True:
        hits = fetch({"q": f"conceptrecid:{CONCEPT_RECID}", "all_versions": "true",
                      "size": PAGE_SIZE, "page": page})
        yield from hits
        if len(hits) < PAGE_SIZE:
            return
        page += 1
''','''    """Yield every record under the concept. A version that is missed here looks "missing",
    and the deposit tool would then publish it a second time. So only an empty page ends the
    list (a server may cap pages below PAGE_SIZE), and a list that cannot be read to its end
    is an error."""
    seen = set()
    for page in range(1, MAX_PAGES + 1):
        hits = fetch({"q": f"conceptrecid:{CONCEPT_RECID}", "all_versions": "true",
                      "size": PAGE_SIZE, "page": page})
        if not hits:
            return
        new = [hit for hit in hits if hit.get("id") not in seen]
        if not new:
            raise RuntimeError(f"Zenodo sent the same records again as page {page}; the list may be incomplete")
        seen.update(hit.get("id") for hit in new)
        yield from new
    raise RuntimeError(f"Zenodo lists more than {MAX_PAGES} pages under {CONCEPT_DOI}; the list may be incomplete")
'''),
('    version = version.strip().lstrip("v")\n    for hit in _concept','    version = normal_version(version)\n    for hit in _concept'),
])
sub("tools/zenodo_deposit.py",[
("import os\nimport re\nimport sys\n","import os\nimport sys\n"),
("from tools.check_zenodo_concept import CONCEPT_DOI, CONCEPT_RECID, check_once\n","from tools.check_zenodo_concept import CONCEPT_DOI, CONCEPT_RECID, check_once, normal_version\n"),
('''An error after "new version" leaves a draft on Zenodo. The tool never deletes it: the FAIL
line names the draft and says whether the publish request was already sent.
''','''An error from "new version" on can leave a draft on Zenodo. The tool never deletes it: the
FAIL line names the draft and says whether the publish request was already sent.
'''),
('''class Api:
    """Thin''','''def _mask(text: str, token: str) -> str:
    """Hide the token. Masking a shorter one would only garble the message; real tokens are longer."""
    return text.replace(token, "***") if len(token) >= 8 else text


class Api:
    """Thin'''),
('            detail = exc.read().decode(errors="replace")[:300]\n','            # Mask before the cut: a token across it would leave its first part unmasked.\n            detail = _mask(exc.read().decode(errors="replace"), self.token)[:300]\n'),
('''def _built_version(version: str) -> str:
    """Spell a tag version the way build tools do in file names: 0.5.0-beta.2 -> 0.5.0b2."""
    short = {"alpha": "a", "beta": "b", "c": "rc", "pre": "rc", "preview": "rc"}
    return re.sub(r"[-_.]?(alpha|a|beta|b|preview|pre|rc|c)[-_.]?(\\d+)",
                  lambda m: short.get(m[1], m[1]) + m[2], version.lower())


''',''),
("    want = _built_version(version)\n","    want = normal_version(version)\n"),
('''    if str(meta.get("version", "")).lstrip("v") != version:
''','''    if normal_version(str(meta.get("version", ""))) != normal_version(version):
'''),
('''    nv = api.call("POST", f"{API}/deposit/depositions/{parent}/actions/newversion")
    draft_url = nv["links"]["latest_draft"]
    publish_sent = False
    try:
''','''    draft_url, publish_sent = None, False
    try:
        nv = api.call("POST", f"{API}/deposit/depositions/{parent}/actions/newversion")
        draft_url = nv["links"]["latest_draft"]
'''),
('''        else:
            state = f"Nothing was published. A draft is left''','''        elif draft_url is None:
            state = (f"Nothing was published. A draft of a new version of record {parent} may exist on Zenodo. "
                     "Look there before a retry")
        else:
            state = f"Nothing was published. A draft is left'''),
('''        text = _describe(exc)
        if len(token) >= 8:  # masking a shorter one would only garble the message; real tokens are longer
            text = text.replace(token, "***")
        print(f"FAIL: {text}", file=sys.stderr)
''','''        print(f"FAIL: {_mask(_describe(exc), token)}", file=sys.stderr)
'''),
])
