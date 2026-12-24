import json,sys
p=sys.argv[1]
raw=open(p,encoding="utf-8").read()
d=json.loads(raw)
assert json.dumps(d,indent=2,ensure_ascii=False)==raw.rstrip("\n"), "format differs"
HYLAND="Hyland, K. (1998). Hedging in Scientific Research Articles. John Benjamins Publishing Company. https://doi.org/10.1075/pbns.54"
LAKOFF=d["epistemic_adverbs"]["citation"]
SALAGER=d["tentative_language"]["citation"]
KB="Kilicoglu, H., & Bergler, S. (2008). Recognizing speculative language in biomedical research articles: a linguistically motivated perspective. BMC Bioinformatics, 9(Suppl 11), S10. https://doi.org/10.1186/1471-2105-9-S11-S10"
BIOSCOPE="Vincze, V., Szarvas, G., Farkas, R., Móra, G., & Csirik, J. (2008). The BioScope corpus: biomedical texts annotated for uncertainty, negation and their scopes. BMC Bioinformatics, 9(Suppl 11), S9. https://doi.org/10.1186/1471-2105-9-S11-S9"
PALMER="Palmer, F. R. (2001). Mood and Modality (2nd ed.). Cambridge University Press. https://doi.org/10.1017/CBO9781139167178"
RFC="Bradner, S. (1997). Key words for use in RFCs to Indicate Requirement Levels (RFC 2119). RFC Editor. https://doi.org/10.17487/RFC2119"
assert d["knowledge_shields"]["citation"]==HYLAND
cites={"modal_verbs":HYLAND,"epistemic_adverbs":HYLAND+"; "+LAKOFF,"approximators":SALAGER+"; "+LAKOFF,
 "evidential_frames":BIOSCOPE+"; "+PALMER,"quantifier_hedges":SALAGER,"negation_hedges":KB}
PRUNE={"can","about","around","some","many","quite","rather","question","doubt"}
out={"_status":"DRAFT: must not be used to score any case until the operator signs off (FR-007a). Applied from the operator's review of 2026-11-14: citations checked and corrected, common non-hedge words pruned, duplicate removed, deontic_modals split out on its own axis. Pending: the hedge-use classifier run with three free models, then operator sign-off. Only the operator changes this status to REVIEWED."}
for k,v in d.items():
    if k=="_status": continue
    terms=[]
    for t in v["terms"]:
        if t in PRUNE or t in terms: continue
        terms.append(t)
    desc=v["description"]
    if k=="epistemic_adverbs":
        desc="Adverbs that modify the degree of certainty, likelihood or category fit of a proposition"
    out[k]={"axis":"epistemic","citation":cites.get(k,v["citation"]),"description":desc,"terms":terms}
out["deontic_modals"]={"axis":"deontic","citation":PALMER+"; "+RFC,
 "description":"Obligation, recommendation and permission markers that set the normative force of a rule. Scored apart from the epistemic axis; may, should and shall also appear in modal_verbs because they carry both senses",
 "terms":["must","shall","should","may","required","optional"]}
open(p,"w",encoding="utf-8").write(json.dumps(out,indent=2,ensure_ascii=False)+"\n")
