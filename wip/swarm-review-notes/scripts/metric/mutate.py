import subprocess,sys,pathlib
d=pathlib.Path(sys.argv[1])/'scoring'; f=d/'hedge_survival.py'; o=f.read_text(encoding='utf-8')
M=[
("last-place","spans[fact[\"id\"]] = found[0].span()","spans[fact[\"id\"]] = found[-1].span()"),
("partial-overlap","any(a <= h.start and h.end <= b for h","any(a < h.end and h.start < b for h"),
("same-term-all-status","same_term += (status == \"retained\" and survivor","same_term += (survivor"),
("first-cat-only","for c in h.categories for t in categories[c]","for c in h.categories[:1] for t in categories[c]"),
("round1","round(survived / hits, 4)","round(survived / hits, 1)"),
("no-inner-survivor","for h in hit.inner:\n        candidates","for h in ():\n        candidates"),
("no-inner-sibling","[(h.term, h.categories[0])] + siblings(h)]","[(h.term, h.categories[0])]]"),
("no-inner-bind","for h in (hit,) + hit.inner)","for h in (hit,))"),
("no-month","masked = _MONTH_MAY.sub","masked = re.compile('(?P<lead>zzz)').sub"),
("month-any-lead",'''r"(?P<lead>(?<![\\w'\\u2019-])(?:[a-z]+|''','''r"(?P<lead>(?<![\\w'\\u2019-])(?:[A-Za-z]+|'''),
("month-lead-masked",'(m.group("lead") or "") + "000"','"0" * len(m.group())'),
("rate2-no-omitted",'kept["hits"] + not_scored["omitted"]','kept["hits"]'),
("gate-prefix","_REVIEWED.fullmatch(self.status)","_REVIEWED.match(self.status)"),
("gate-no-date-check","            except ValueError:\n                return True","            except ValueError:\n                pass"),
("no-dup","    if duplicates:","    if False:"),
("no-single-draft",'**({"_DRAFT": DRAFT_MARKER} if lexicon.draft else {}),\n        "status"','"status"'),
("no-extra",'sorted(set(verdicts) - {f["id"] for f in gold["facts"]})','[]'),
("err-rc0",'return 1 if results["errors"] else 0','return 0'),
("err-writes-out",'if args.out and results["errors"]:','if False:'),
("err-silent",'print(f"ERROR: {error}", file=sys.stderr)','pass'),
("err-unnamed",'raise ValueError(f"{path}: {e}") from e','raise'),
("no-status-check","if status not in CLAIM_STATUSES:","if False:"),
("no-type-check","if not isinstance(fact.get(key), (str, type(None))):","if False:"),
]
i=o.index('def main('); print(o[i:])
import re
for m in re.finditer(r'return 1\n',o[i:]): M.append(("unknown-case-rc0",o[i:][m.start()-120:m.end()],o[i:][m.start()-120:m.start()]+"return 0\n"))
try:
  for n,a,b in M:
    if o.count(a)!=1: print("BAD",n,o.count(a)); continue
    f.write_text(o.replace(a,b),encoding='utf-8')
    r=subprocess.run([sys.executable,'-m','pytest','-q','-x','-p','no:cacheprovider','test_hedge_survival.py'],cwd=d,capture_output=True,text=True)
    print("killed  " if r.returncode==1 else "SURVIVED rc=%d"%r.returncode,n)
finally: f.write_text(o,encoding='utf-8')
