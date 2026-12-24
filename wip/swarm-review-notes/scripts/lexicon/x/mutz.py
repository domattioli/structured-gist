import subprocess,sys,shutil
from pathlib import Path
S=Path(sys.argv[1]); R=S/"mz"; shutil.rmtree(R,ignore_errors=True); shutil.copytree(S/"build",R,ignore=shutil.ignore_patterns("skills","results","__pycache__"))
D="tools/zenodo_deposit.py"; C="tools/check_zenodo_concept.py"
M=[(D,"len(token) >= 8","len(token) >= 800"),(D,".strip()\n    if not token","\n    if not token"),(D,"if len(token.split()) > 1:","if False:"),(D,"        publish_sent = True\n",""),(D,"        publish_sent = True\n        pub = api.call(\"POST\", f\"{draft_url}/actions/publish\")","        pub = api.call(\"POST\", f\"{draft_url}/actions/publish\")\n        publish_sent = True"),
(D,"    if wrong:","    if len(wrong) == len(files):"),(D,"    if wrong:","    if False:"),(D,'"c": "rc", ',''),(D,'"pre": "rc", ',''),(D,'"alpha": "a", ',''),(D,"(\\d+)\",","(\\d*)\","),(D,"!= CONCEPT_RECID and parent","!= CONCEPT_RECID or parent"),(D,"    if str(parent.get(\"conceptrecid\"))","    if False and str(parent.get(\"conceptrecid\"))"),
(D,"    files = release_files(dist, version)\n    meta = load_metadata(zenodo_json, version)\n    parent = latest_record_id(fetch)\n","    parent = latest_record_id(fetch)\n    files = release_files(dist, version)\n    meta = load_metadata(zenodo_json, version)\n"),
(D,'str(draft["conceptrecid"]) != CONCEPT_RECID','False'),(D,'    if pub.get("conceptdoi") != CONCEPT_DOI:','    if False:'),(D,"    if status == \"stray\":","    if False:"),(D,"    if status == \"ok\":\n        return 0\n","    if False:\n        return 0\n"),
(D,' from exc\n',' from None\n'),(D,'            api.call("DELETE", f"{draft_url}/files/{f[\'id\']}")','            pass'),(C,"PAGE_SIZE = 25","PAGE_SIZE = 10"),(C,"        page += 1","        page += 2"),(C,"if len(hits) < PAGE_SIZE","if page >= 3 or len(hits) < PAGE_SIZE"),(D,'p.suffix in (".whl", ".gz")','p.suffix in (".whl",)'),(D,"_describe(exc)}. {state}","exc}. {state}")]
for i,(f,a,b) in enumerate(M):
    src=(S/"build"/f).read_text(); 
    if src.count(a)<1: print(i,"NOT FOUND",a[:50]); continue
    (R/f).write_text(src.replace(a,b,1)); r=subprocess.run([sys.executable,"-m","pytest","-q","-x","-p","no:cacheprovider","tests/test_zenodo_deposit.py","tests/test_zenodo_concept_check.py"],cwd=R,capture_output=True,text=True)
    print(i,"killed" if r.returncode==1 else ("SURVIVED" if r.returncode==0 else "rc%d"%r.returncode),repr(a[:60]),"->",repr(b[:60])); (R/f).write_text(src)
