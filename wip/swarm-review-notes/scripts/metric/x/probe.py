import sys; sys.path.insert(0,sys.argv[1]+'/skills/structured-gist/benchmarks/semantic-compression/scoring')
import findability as f
src=f.tokenize("alpha beta gamma delta")
def run(name,facts,rels,jf,jr):
    gold={"facts":[{"id":i,"source_quote":q} for i,q in facts],"relations":[{"id":i,"source_quote":q,"fact_ids":[]} for i,q in rels],"questions":[]}
    j={"facts":{i:{"status":s,"evidence":e} for i,s,e in jf}}
    if jr is not None: j["relations"]={i:{"status":s,"evidence":e} for i,s,e in jr}
    try:
        b=f.build_case_baseline(gold,src); al=f.align_units_to_source(gold,src); g=f.locate_all_gist_positions(gold,j,src)
        ret,ex=f.build_retained_units(gold,j,al,g,f.STRICT_STATUSES)
        v=f.score_question_view(["r1"],j,b,g,f.STRICT_STATUSES)
        print(name,'| diag',v.get('eligible'),v.get('reasons'),v.get('gist_first_start'),'| headline retained',{k:x.kind for k,x in ret.items()},'excluded',ex)
    except Exception as e: print(name,type(e).__name__,e)
run('fact r1 retained',[("r1","alpha beta")],[],[("r1","retained","alpha beta")],[])
run('fact r1, no relations key',[("r1","alpha beta")],[],[("r1","retained","alpha beta")],None)
run('relation r1 retained',[],[("r1","gamma")],[],[("r1","retained","gamma")])
run('relation r1 no verdict',[],[("r1","gamma")],[],[])
run('both, fact kept rel lost',[("r1","alpha beta")],[("r1","gamma")],[("r1","retained","alpha beta")],[("r1","lost","")])
run('both, fact omitted rel kept',[("r1","alpha beta")],[("r1","gamma")],[("r1","omitted","")],[("r1","retained","gamma")])
run('both, rel no verdict',[("r1","alpha beta")],[("r1","gamma")],[("r1","retained","alpha beta")],[])
