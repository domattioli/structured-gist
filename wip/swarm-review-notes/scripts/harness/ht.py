import sys,time,json,signal
sys.path.insert(0, sys.argv[1]+"/scoring")
import hedge_survival as hs
class TO(BaseException): pass
def h(*a): raise TO()
signal.signal(signal.SIGALRM,h)
def t(name,f):
    signal.alarm(12); s=time.time()
    try: f(); r="ok"
    except TO: r="TIMEOUT 12s"
    except Exception as e: r=type(e).__name__+str(e)[:60]
    signal.alarm(0); print(f"{name}: {time.time()-s:.2f}s {r}",flush=True)
for n in (5000,20000,80000):
    t(f"_a line {n}",lambda:hs._prepare("x _a "*(n//5)))
    t(f"backtick alt {n}",lambda:hs._prepare("`` a ` b "*(n//9)))
    t(f"ticks only {n}",lambda:hs._prepare("` a `` b ``` c "*(n//15)))
    t(f"open fences {n}",lambda:hs._prepare("".join("`"*(3+i%7)+f"x{i}\ntext\n" for i in range(n//12))))
    t(f"dots {n}",lambda:hs._prepare("a."*(n//2)))
    t(f"slashes {n}",lambda:hs._prepare("a/"*(n//2)))
    t(f"spaces {n}",lambda:hs._prepare("may"+" "*n+"x"))
    t(f"newline-spaces {n}",lambda:hs._prepare(("word"+" "*50+"\n")*(n//55)))
    t(f"hyphen {n}",lambda:hs._prepare("-"*n))
lex=hs.load_lexicon(allow_draft=True)
for w in (2000,10000,40000):
    src="The disk may likely fail and it might be slow. "*(w//10)
    t(f"score {w} words {len(src)} chars",lambda:hs.score_hedges(src,{"facts":[{"id":"f","source_quote":"The disk may likely fail"}]},"- may",{"f":{"status":"retained"}},lex))
src="The disk may fail in case %d. "
for n in (2000,5000):
    s="".join(src%i for i in range(n)); g={"facts":[{"id":f"f{i}","source_quote":(src%i).strip()} for i in range(n)]}
    t(f"gold {n} facts {len(s)} chars",lambda:hs.score_hedges(s,g,"- may",{f"f{i}":{"status":"retained"} for i in range(n)},lex))
