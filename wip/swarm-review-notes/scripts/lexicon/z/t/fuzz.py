import sys,random,math,json
sys.path.insert(0,'.')
import plot,prompts
random.seed(1); bad=0
for _ in range(100000):
    lo=random.choice([0,0.0,-random.random()*10**random.randint(-1,3)]); hi=lo+random.random()*10**random.randint(-3,6)
    if random.random()<.2: hi=lo+random.choice([1,2,2.5,5,10])*10.0**random.randint(-3,5)*random.choice([4,5])
    try:
        t=plot.nice_ticks(lo,hi,random.choice([4,5]))
        assert t[0]<=lo+1e-9 and t[-1]>=hi-1e-9 and len(t)<=12, (lo,hi,t)
    except Exception as e:
        bad+=1
        if bad<5: print(type(e).__name__, e, lo, hi)
print('tick failures',bad)
def tryj(s):
    try: return prompts.extract_json(s)
    except Exception as e: return type(e).__name__
print(tryj('Note {a} then [1,2]'), tryj('```json\n[]\n```'), tryj('I checked [all].\n[{"source_supported": true}]'), tryj('null'), tryj('```\nx\n```\n{"a":1}'))
print(repr(prompts.extract_outline('```text\n- a\n```\n\n```text\n- b\n```')), repr(prompts.extract_outline('```\n- a\n```')), repr(prompts.extract_outline('```text\r\n- a\r\n```\r\n')), repr(prompts.extract_outline('```text\n- a')))
