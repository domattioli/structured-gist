import subprocess,sys
P='ml/skills/structured-gist/tests/lint_outline.py'; src=open(P).read()
M={
 'no reset on shallower':("        del last_letters[depth + 1:]\n",""),
 'reset depth itself':("del last_letters[depth + 1:]","del last_letters[depth:]"),
 'no lower':("{'uroman': 'ualpha', 'lroman': 'lalpha'}","{'uroman': 'ualpha'}"),
 'no upper':("{'uroman': 'ualpha', 'lroman': 'lalpha'}","{'lroman': 'lalpha'}"),
 'no order check':(" and marker == chr(ord(last_letters[depth]) + 1)"," and len(marker) == 1"),
 'any later letter':("marker == chr(","marker >= chr("),
 'always letter after letter':(" and marker == chr(ord(last_letters[depth]) + 1)",""),
 'store at any family':("        if family in ('ualpha', 'lalpha'):\n            last_letters","        if marker.isalpha() and len(marker)==1:\n            last_letters"),
 'store upper only':("if family in ('ualpha', 'lalpha'):\n            last","if family in ('ualpha',):\n            last"),
 'global not per depth':("last_letters[depth] and marker == chr(ord(last_letters[depth]) + 1)","any(last_letters) and marker == chr(ord([x for x in last_letters if x][-1]) + 1)"),
}
def run():
    r=subprocess.run(['/tmp/claude-0/s/571407015101/scratchpad/METRIC/x/q/../venv/bin/python','-m','pytest','-q','-x','-p','no:cacheprovider','skills/structured-gist/tests/test_lint.py'],cwd='ml',capture_output=True,text=True)
    return r.returncode, r.stdout.strip().splitlines()[-1]
print('base',run())
for k,(a,b) in M.items():
    assert src.count(a)==1,(k,src.count(a))
    open(P,'w').write(src.replace(a,b)); rc,l=run(); print('KILLED ' if rc else 'SURVIVED',k,l)
open(P,'w').write(src)
