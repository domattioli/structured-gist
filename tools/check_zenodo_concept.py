"""Check that Zenodo archived a release under the structured-gist concept DOI.

Run after the GitHub release. Zenodo archives a few minutes later, so the check retries.
Exit 0: a record for the version sits under the concept. Exit 1: the record is missing
after the last try, or it sits under another concept (a stray record).

    python3 tools/check_zenodo_concept.py 0.11.0 [--attempts 10] [--interval 60]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.parse
import urllib.request

CONCEPT_RECID = "22670068"
CONCEPT_DOI = "10.5281/zenodo.22670068"
API = "https://zenodo.org/api/records"
PAGE_SIZE = 25
MAX_PAGES = 100

_PEP440 = re.compile(
    r"(\d+(?:\.\d+)*)"
    r"(?:[-_.]?(alpha|a|beta|b|preview|pre|rc|c)[-_.]?(\d*))?"
    r"(?:-(\d+)|[-_.]?(post|rev|r)[-_.]?(\d*))?"
    r"(?:[-_.]?(dev)[-_.]?(\d*))?")
_PRE = {"alpha": "a", "beta": "b", "c": "rc", "pre": "rc", "preview": "rc"}


def _get(params: dict) -> list:
    url = API + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "structured-gist-zenodo-check"})
    with urllib.request.urlopen(req, timeout=30) as resp:  # noqa: S310 (fixed https URL)
        return json.load(resp)["hits"]["hits"]


def normal_version(version: str) -> str:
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


def _concept_records(fetch):
    """Yield every record under the concept. A version that is missed here looks "missing",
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


def check_once(version: str, fetch=_get) -> tuple[str, str]:
    """Return (status, message). status: ok, stray, missing."""
    version = normal_version(version)
    for hit in _concept_records(fetch):
        if _version(hit) == version:
            if hit.get("conceptdoi") != CONCEPT_DOI:
                return "stray", f"record {hit.get('id')} has conceptdoi {hit.get('conceptdoi')}, want {CONCEPT_DOI}"
            return "ok", f"record {hit.get('id')} version {version} under {CONCEPT_DOI}"
    for hit in fetch({"q": "title:structured-gist", "all_versions": "true", "sort": "mostrecent", "size": PAGE_SIZE}):
        if _version(hit) == version and str(hit.get("conceptrecid")) != CONCEPT_RECID:
            return "stray", (f"record {hit.get('id')} version {version} sits under concept "
                             f"{hit.get('conceptdoi')}, not {CONCEPT_DOI}; see CONTRIBUTING.md")
    return "missing", f"no Zenodo record for version {version} yet"


def main(argv=None, fetch=_get, sleep=time.sleep) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("version")
    ap.add_argument("--attempts", type=int, default=10)
    ap.add_argument("--interval", type=float, default=60.0)
    args = ap.parse_args(argv)
    msg = ""
    for attempt in range(1, args.attempts + 1):
        try:
            status, msg = check_once(args.version, fetch)
        except Exception as exc:  # network or API error: retry, never pass
            status, msg = "missing", f"Zenodo query failed: {exc}"
        print(f"attempt {attempt}/{args.attempts}: {status}: {msg}")
        if status == "ok":
            return 0
        if status == "stray":
            print(f"FAIL: {msg}", file=sys.stderr)
            return 1
        if attempt < args.attempts:
            sleep(args.interval)
    print(f"FAIL: {msg} after {args.attempts} attempts", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
