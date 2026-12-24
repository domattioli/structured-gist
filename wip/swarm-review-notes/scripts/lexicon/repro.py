import sys; sys.path.insert(0, sys.argv[1]); import hedge_survival as h
L = h.load_lexicon(allow_draft=True)
def r(src, out, quote=None):
    x = h.score_hedges(src, {"facts": [{"id": "f1", "source_quote": quote or src}]}, out, {"f1": {"status": "retained"}}, L)["axes"]["epistemic"]
    return x["hedge_survival_rate"], x["hits"], x["unbound"]
print("nested ", r("It seems likely that the disk is full.", "- Disk likely full"))
print("nested2", r("The key may not be valid.", "- Key may be invalid"))
print("quote  ", r("It seems likely that the disk is full.", "- Disk full", "likely that the disk is full."))
print("month  ", r("We shipped it in May.", "- Shipped"))
print("month2 ", r("The disk might be full.", "- Disk full\n- Shipped in May"))
