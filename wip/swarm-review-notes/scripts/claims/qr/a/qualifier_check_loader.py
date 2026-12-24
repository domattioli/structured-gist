import types,sys
T='/home/user/structured-gist/.claude/worktrees/agent-a53ef4c02e424451a/skills/structured-gist/tests/'
sys.path.insert(0,T)
def rep(s,a,b):
    assert s.count(a)==1,(s.count(a),a); return s.replace(a,b)
V={
 'base':[],
 'attr':[("states=row[2] != 'attr' and bool(stems[i])","states=bool(stems[i])")],
 'scope4':[("_MAX_SCOPE = 6","_MAX_SCOPE = 4")],
 'scope3':[("_MAX_SCOPE = 6","_MAX_SCOPE = 3")],
 'head':[("head_at = stems | above if claim.qualifier in ('no', 'neither', 'nor') else stems","head_at = stems | above")],
 'echo':[("_MIN_ECHO = 0.5","_MIN_ECHO = 0.34"),("_SHORT_ECHO = 0.75","_SHORT_ECHO = 0.5")],
 'cov5':[("_MIN_COVERAGE = 0.66","_MIN_COVERAGE = 0.5")],
 'exc':[("r\"unless except(?:ions?|ing)? exclud\\w+ exclusions? exempt\\w* other_than if but \\w+n't not no only\"","r\"unless except(?:ions?|ing)? exclud\\w+ exclusions? exempt\\w* other_than if but only\"")],
 'nots':[("only not_x","")],
}
V['unlessonly']=[("    if claim.qualifier.endswith('yet') and _PENDING.search(text):","    if claim.family == 'negation' and 'unless' in claim.clause.lower() and _CARRIES['restriction'].search(text):\n        return True\n    if claim.qualifier.endswith('yet') and _PENDING.search(text):")]
V['attr3']=[("states=row[2] != 'attr' and bool(stems[i])","states=bool(stems[i]) and (row[2] != 'attr' or len(stems[i]) >= 3)")]
V['until']=[("    if claim.qualifier.endswith('yet') and _PENDING.search(text):","    if claim.family == 'negation' and re.search(r'\\b(?:unless|until)\\b', claim.clause.lower()) and re.search(r'\\b(?:only|once|after|when)\\b', text):\n        return True\n    if claim.qualifier.endswith('yet') and _PENDING.search(text):")]
def load(v):
    s=open(T+'qualifier_check.py',encoding='utf-8').read()
    for x in v.split('+'):
        for a,b in V[x]: s=rep(s,a,b)
    m=types.ModuleType('qualifier_check'); m.__file__=T+'qualifier_check.py'; sys.modules['qualifier_check']=m; exec(compile(s,'qc','exec'),m.__dict__); return m
