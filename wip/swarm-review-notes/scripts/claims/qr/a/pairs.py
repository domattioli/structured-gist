"""Yield (pair_id, source_path, outline_path) for every recorded pair."""
import sys
from pathlib import Path
B = Path(sys.argv[1]) if len(sys.argv) > 1 and Path(sys.argv[1]).is_dir() else Path('/home/user/structured-gist/.claude/worktrees/agent-a53ef4c02e424451a/skills/structured-gist/benchmarks')
def pairs():
    for r in sorted((B/'renderings').glob('*/*.md')):
        s = B/'corpus/sources'/(r.parent.name+'.md')
        if s.exists(): yield f'corpus/{r.parent.name}/{r.stem}', s, r
    sc = B/'semantic-compression'
    for r in sorted(sc.glob('pressure-tests/*/renderings/**/*.md'))+sorted(sc.glob('regression/*/renderings/**/*.md')):
        rel = r.relative_to(sc); case = sc/rel.parts[0]/rel.parts[1]
        yield str(rel.with_suffix('')).replace('renderings/',''), case/'source.md', r
    for r in sorted((sc/'external-validation/evaluation').glob('*/renderings/*/*.md')):
        ds = r.parts[-4]; cid = r.parts[-2]
        s = sc/'external-validation'/ds/'cases'/cid/'source.md'
        yield f'{ds}/{cid}/{r.stem}', s, r
if __name__ == '__main__':
    n = 0
    for i,s,r in pairs():
        n += 1
        if not s.exists(): print('MISSING', s)
    print(n)
