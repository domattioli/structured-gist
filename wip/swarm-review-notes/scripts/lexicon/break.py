import json,sys,random
sys.path.insert(0,sys.argv[1]+"/scoring")
import hedge_survival as hs
from pathlib import Path
L=hs.load_lexicon(allow_draft=True)
def s(src,out,quotes=None,ver=None,**extra):
    quotes=quotes or {"f1":src}
    gold={"facts":[{"id":i,"source_quote":q,**extra.get(i,{})} for i,q in quotes.items()]}
    ver=ver if ver is not None else {i:{"status":"retained"} for i in quotes}
    r=hs.score_hedges(src,gold,out,ver,L)
    e,d=r["axes"]["epistemic"],r["axes"]["deontic"]
    return dict(E=(e["hedge_survival_rate"],e["survived"],e["hits"],"unb",e["unbound"]),D=(d["hedge_survival_rate"],d["survived"],d["hits"]),hits=[(h["axis"][0],h["term"],h["matched_term"]) for h in r["hits"]],miss=r["facts_quote_not_in_source"],rep=r["facts_quote_repeated"])
def t(name,*a,**k):
    try: print(name,"=>",s(*a,**k))
    except Exception as x: print(name,"=> EXC",type(x).__name__,x)
print("== nested")
t("it seems likely that","It seems likely that the disk is full.","- Disk likely full")
t("it is possible that","It is possible that the disk is full.","- Disk full: possible")
t("may not be","The key may not be valid.","- Key may be invalid")
t("several of","Several of the hosts failed.","- Several hosts failed")
t("I think","I think it is DNS.","- probably DNS")
print("== boundary")
t("long hit crosses quote","It seems likely that the disk is full.","- Disk full",{"f1":"likely that the disk is full"})
print("== month")
for x in ["We shipped it in May.","Since May the disk is full.","Released May, 2026.","Due by early May."]: t(x,x,"- x")
t("month as survivor","The disk might be full.","- Disk full\n- Shipped in May")
t("May 3 hosts","May 3 hosts share a key?","- x")
print("== url/path dash")
t("url dash","See https://a.b/c\u2014likely stale.","- likely stale")
t("url comma","See (https://a.b/c),likely stale.","- x")
t("path slash","Both and/or.likely","- x")
t("and/or","Keys may/might.fail here","- x")
t("bullets path","and/or may fail","- x")
t("quoted path","Use read/write (may/should/must.not).","- x")
t("indented code","Run this:\n\n    # this should work\n    may fail\n","- x")
t("unclosed fence","Run:\n\n```sh\n# this should work\n","- x",{"f1":"Run:"})
t("blockquote","> It\n> seems that disk is full.","- it seems so")
t("hyphen compounds","The disk is most-likely full.","- x")
t("html comment out","Disk may be full.","<!-- may -->\n- Disk full")
print("== cross-axis survivor")
t("epi carried by deontic should","The disk may be full.","- Disk full\n- Operators should restart")
print("== verdict shapes")
t("no verdict","It may fail.","- x",ver={})
t("verdict w/o fact","It may fail.","- x",{"f1":"It may fail."},{"f1":{"status":"retained"},"f99":{"status":"retained"}})
t("no status key","It may fail.","- x",ver={"f1":{"evidence":""}})
t("status None","It may fail.","- x",ver={"f1":{"status":None}})
t("status list","It may fail.","- x",ver={"f1":{"status":["retained"]}})
t("verdict string","It may fail.","- x",ver={"f1":"retained"})
t("caps status","It may fail.","- x",ver={"f1":{"status":"Retained"}})
t("verdict list","It may fail.","- x",ver=[{"id":"f1","status":"retained"}])
t("attaches null","It may fail.","- x",f1={"attaches_to":None})
t("attaches self/unknown","It may fail.","- x",f1={"attaches_to":"zz"})
g={"facts":[{"id":"f1","source_quote":"A may x"},{"id":"f1","source_quote":"B is y"}]}
r=hs.score_hedges("A may x. B is y.",g,"- x",{"f1":{"status":"retained"}},L); print("dup ids",r["axes"]["epistemic"]["hits"],r["axes"]["epistemic"]["unbound"])
print("== curly"); t("curly","It\u2019s \u201clikely\u201d stale","- \u201clikely\u201d")
t("bold split","It is **like**ly stale","- x"); t("soft hyphen","It is like\u00adly stale","- x"); t("zero width","It is \u200blikely stale","- x")
t("nfd","caf\u0065\u0301 may fail","- may")
print("== fuzz")
random.seed(1); A=["may","`","``","```","\n","\n\n"," ","*","**","_","__","~~","<u>","</u>","\\","-","- ","\u2014","'","\u2019",".","/","https://a.b","May","3","likely","it","seems","that","x","\t","\r\n","\u00a0","(",")","A. ","\u21aa ","~/x","é","ß","İ","ǆ","²","़"]
bad=0
for i in range(60000):
    txt="".join(random.choice(A) for _ in range(random.randint(1,25)))
    for o in(0,1):
        try: hs._prepare(txt,bool(o))
        except Exception as x:
            bad+=1
            if bad<6: print(type(x).__name__,x,repr(txt),o)
print("fuzz bad",bad)
