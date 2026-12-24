import sys,io,contextlib,urllib.request,urllib.error,json
from pathlib import Path
S=Path(sys.argv[1]); sys.path.insert(0,sys.argv[2])
import tools.zenodo_deposit as zd, tools.check_zenodo_concept as zc
TOK="tokTOKtok1234567890secretABCDEFGHIJ"
P={"id":1,"conceptrecid":zc.CONCEPT_RECID,"conceptdoi":zc.CONCEPT_DOI,"metadata":{"version":"0.11.0"}}
z=S/"z.json"; z.write_text(json.dumps({"version":"0.12.0"}))
for pad in (250,275,285,295):
    def uo(req,timeout=None): raise urllib.error.HTTPError(req.full_url,401,"no",{},io.BytesIO(("x"*pad+"Bearer "+TOK).encode()))
    urllib.request.urlopen=uo; o=io.StringIO()
    with contextlib.redirect_stdout(o),contextlib.redirect_stderr(o): rc=zd.main(["v0.12.0","--dist",str(S/"dist-0.12.0"),"--zenodo-json",str(z)],fetch=lambda p:[P] if p["q"].startswith("c") else [],env={"ZENODO_TOKEN":TOK})
    print(pad,rc,o.getvalue().strip()[-60:])
