import subprocess,sys,shutil
from pathlib import Path
S=Path(sys.argv[1]); K="skills/structured-gist"; F="render/claim_list.py"
M={"q":[("s+(?:doubt|matter)'","s+(?:matter)'"),("r'|(?<=, )as(?=","r'|(?<=,,)as(?="),("|n['’]t)\\s+(?:(?:yet","|n[']t)\\s+(?:(?:yet"),("_W + r'no\\.?\\s*#?\\d',","_W + r'no\\.?\\s*#?\\d+(?!\\w)',"),("    if possibility or _EPISTEMIC.search(t):\n        return 'epistemic_hedge'\n    if permission or _DEONTIC.search(t):\n        return 'deontic_hedge'","    if permission or _DEONTIC.search(t):\n        return 'deontic_hedge'\n    if possibility or _EPISTEMIC.search(t):\n        return 'epistemic_hedge'"),("    t = _URL.sub(_MASK, t)\n",""),("    t = _ASIDE.sub(' ', t)\n",""),("    if whole:\n        t = whole.group(1)\n",""),("(?<!the )(?<!a )(?<!any )(?<!no )",""),("r'(?!\\s+do\\s+with\\b)'","r''"),("r'(?<!equally )(?<!as )(?<!how )'","r''"),("r\"\\b\\w+n['’]t\\b|\"","r\"\\b\\w+n[']t\\b|\""),("{2,}\\s*\\)'","{1,}\\s*\\)'")],
"bare":[("len(cleaned.split()) < 2 or ",""),("'open questions'","'x'"),(" or not _BLOCK_START.match(line)"," ") if False else ("and not _BLOCK_START.match(line)",""),("node_open and not follows_blank","node_open"),("            node_open = False\n","            pass\n"),("reduce(gcd, indents, 0) or 2","4"),("reduce(gcd, indents, 0) or 2","reduce(gcd, indents, 0) or 1"),("offset + source.rfind(text)","offset + source.find(text)"),("offset + len(source.rstrip())","offset + len(source)"),("                break\n            inside = True","                pass\n            inside = True"),("if is_block_mode and line.startswith('```'):","if line.startswith('```'):"),("(?:#{1,6}\\s|```|[|>])","(?:#{1,6}\\s|[|>])"),("(?:#{1,6}\\s|```|[|>])","(?:#{1,6}\\s|```)"),("cleaned.lower() in preset_labels","cleaned in preset_labels")],
"sch":[(" or isinstance(value, bool)",""),("value < schema['minimum']","value <= schema['minimum']"),("if not schema['additionalProperties']:","if False:"),("for key in schema['required'] if key not in value","for key in []"),("'enum' in schema and","False and"),("errors += _schema_errors(value[key]","_schema_errors(value[key]")],
"cli":[("sys.stdin.reconfigure(encoding='utf-8')","pass"),("if hasattr(sys.stdin, 'reconfigure'):","if True:")]}
for b,ms in M.items():
    R=S/("m"+b); shutil.rmtree(R,ignore_errors=True); shutil.copytree(S/b/K,R,ignore=shutil.ignore_patterns("benchmarks","__pycache__"))
    for i,(a,c) in enumerate(ms):
        p=R/F; s=p.read_text()
        if a not in s: print(b,i,"NOT FOUND",a[:50]); continue
        p.write_text(s.replace(a,c,1)); r=subprocess.run([sys.executable,"-m","pytest","-q","-x","-p","no:cacheprovider","render","tests/test_claim_list_cli.py"],cwd=R,capture_output=True,text=True); p.write_text(s)
        if r.returncode!=1: print(b,i,"SURVIVED" if r.returncode==0 else "rc%d"%r.returncode,repr(a[:60]),"->",repr(c[:45]))
    print(b,len(ms),"mutations done")
