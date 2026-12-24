import sys,json,re,tempfile
from pathlib import Path
sys.path.insert(0,sys.argv[1]); import fetch_sources as f
f.time.sleep=lambda s:None
ROWS=[{"id":f"r{i}"} for i in range(250)]
def server(short_at=None,die_at=None):
    st={"n":0}
    def g(url,timeout=60):
        if "/api/datasets/" in url: return {"sha":"abc"}
        o=int(re.search(r"offset=(\d+)",url)[1]); l=int(re.search(r"length=(\d+)",url)[1])
        if l==1: return {"num_rows_total":250,"rows":[{"row":ROWS[0]}]}
        if die_at is not None and o>=die_at: raise RuntimeError("connection lost")
        rows=ROWS[o:o+l]
        if o==short_at: rows=rows[:60]
        return {"rows":[{"row":r} for r in rows]}
    return g
def go(c,**k):
    f._get_json=server(**k); f._get=lambda *a,**k:b""
    try: f.fetch_hotpotqa(c); return "ok"
    except BaseException as e: return f"{type(e).__name__}: {str(e)[:90]}"
def ids(c):
    p=c/"hotpotqa/distractor_validation.jsonl"
    if not p.exists(): return None
    x=[json.loads(l)["id"] for l in p.read_text().splitlines()]; return f"rows {len(x)}, distinct {len(set(x))}, equal upstream {x==[r['id'] for r in ROWS]}"
c=Path(tempfile.mkdtemp()); print("1 short page, first run :",go(c,short_at=100),ids(c)); print("1 rerun, healthy server  :",go(c),ids(c))
c=Path(tempfile.mkdtemp()); print("2 lost at row 200        :",go(c,die_at=200)); p=c/"hotpotqa/distractor_validation.jsonl.partial"; print("2 clean resume           :",go(c),ids(c))
c=Path(tempfile.mkdtemp()); go(c,die_at=200); p=c/"hotpotqa/distractor_validation.jsonl.partial"; p.write_text(p.read_text()[:-6]); print("3 cut last line, resume  :",go(c),ids(c)); print("3 again                  :",go(c),ids(c))
