import sys; sys.path.insert(0,"scoring"); sys.path.insert(0,"../../tests")
import text_norm as t
S="cost is 3 * 4 and rate 5 * 2 overall"
print(t.tokenize(S), t.contains_contiguous(t.tokenize("cost is 3 * 4"),t.tokenize(S)))
S="Match `*.md` and `*.py` files"
print(t.tokenize(S), t.contains_contiguous(t.tokenize("`*.md`"),t.tokenize(S)))
S="* item one\n* item two\n* item three"
print(t.tokenize(S), [t.contains_contiguous(t.tokenize(x),t.tokenize(S)) for x in("item one","item two","item one item two")])
for s in ["**a *b* c**","***x***","**bold\nacross lines**","_important_ note","__bold__","snake_case_name","a — b","wait… done","`__init__`","5 < 6 -> yes","**`code`**","[text](http://x.y)","“q”","e\u0301t\u00e9","a\u00a0b", "~~a~b~~","foo **bar"]:
    print(repr(s), t.tokenize(s))
import structural_linkage as sl
print(sl.marker_and_label("restart. Then the pod came back"), sl.marker_and_label("mix. Then"), sl.marker_and_label("etc. and more"))
import combine
try: print(combine.score_semantic({"facts":[{"id":"f1","weight":0}]},{}))
except Exception as e: print(type(e),e)
r=combine.score_semantic({"facts":[{"id":"f1","weight":1}]},{"facts":{"f1":{"status":"Retained"}},"hallucinations":[{"claim":"x","source_supported":None}]})
print(r)
