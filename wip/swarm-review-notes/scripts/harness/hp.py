import sys, json, time, unicodedata
sys.path.insert(0, sys.argv[1]+"/scoring")
import hedge_survival as hs
from pathlib import Path
import tempfile
T=Path(tempfile.mkdtemp())
def lexi(**kw):
    d={"_status":"REVIEWED","modals":{"terms":["may","might","could","should","would"]},"adv":{"terms":["likely","possibly","probably"]},
       "frames":{"terms":["it seems","it seems likely that","I would suggest"]},"deontic_modals":{"axis":"deontic","terms":["must","should","may","required"]}}
    d.update(kw); p=T/"l.json"; p.write_text(json.dumps(d)); return hs.load_lexicon(p)
L=lexi()
def go(src,out,st="retained",lex=L):
    r=hs.score_hedges(src,{"facts":[{"id":"f1","source_quote":src}]},out,{"f1":{"status":st}},lex); return r
def show(name,src,out="",ax="epistemic",lex=L):
    try:
        r=go(src,out,lex=lex); print(f"{name}: hits={[(h['term'],h['matched_by'],h['matched_term']) for h in r['hits'] if h['axis']==ax]} rate={r['axes'][ax]['hedge_survival_rate']} missing={r['facts_quote_not_in_source']}")
    except BaseException as e: print(f"{name}: {type(e).__name__}: {e}")
show("might've source","The cache might've expired.","- Cache might have expired")
show("might've outline","The cache might have expired.","- Cache might've expired")
show("link+emdash","Host is [Acme](https://acme.com)\u2014likely down.","- Acme\u2014likely down")
show("url+emdash outline","The host is likely down.","- See https://acme.com\u2014likely down")
show("May Marketing","May Marketing publish the post?","","deontic")
show("May Mark","May Mark approve it?","","deontic")
show("May Separate","What May Separate Teams","","deontic")
show("Phase 2 May","Phase 2 May slip.","","deontic")
show("wrap no-punct","The disk is full\nMay need a restart","","deontic")
show("NFD in code","The `cafe\u0301` host is likely down.","- likely")
show("NFD url","See https://x.y/cafe\u0301 it is likely down.","- likely")
show("dotless","L\u0130KELY \u0131t seems \u00df likely \u1e9e possibly","- likely")
show("ar digits","`\u0663\u0664 may` is likely \u0663 may","- likely")
show("negation inner","I would suggest a restart.","- should restart")
show("inner sibling","It seems likely that the disk failed.","- Backup probably fine")
show("across para","Choose option it\n\nSeems fine.","")
show("regex chars",  "a+b (maybe) may* [x]","- a+b", lex=lexi(x={"terms":["a+b","(maybe)","c++","[x]","$5"]}))
show("empty cat","It may fail.","- may", lex=lexi(x={"terms":[]}))
for bad in ({"x":{"terms":"may"}},{"x":{"axis":"epistemic"}},{"x":["may"]},{"_status":"REVIEWED 2026-12-23: rejected, do not use"},{"_status":"REVIEWED 2099-01-01"}):
    try: l=lexi(**bad); print(bad,"ACCEPTED", l.axes["epistemic"].get("x"))
    except BaseException as e: print(bad,type(e).__name__,e if len(str(e))<80 else str(e)[:80])
print(hs.load_lexicon.__doc__[:20])
