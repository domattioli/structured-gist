import subprocess,pathlib
D='skills/structured-gist/'; KG=D+'scripts/kg.py'; R=D+'scripts/kg_render.py'; T=D+'tests/test_kg.py'
M=[
('malformed',KG,T,[('oserr','(ValueError, OSError)','(json.JSONDecodeError, OSError)'),('src',"if 'source_id' not in graph:",'if False:'),('list','if not isinstance(items, list):','if False:'),('item','if not isinstance(item, dict):','if False:'),('id',"if not isinstance(node.get('id'), (str, int)):",'if False:'),('idint',"node.get('id'), (str, int)","node.get('id'), str"),('txt',"if not isinstance(node.get(key, ''), str):",'if False:'),('edge',"if not isinstance(edge.get(key, ''), (str, int)):",'if False:'),('top','if not isinstance(graph, dict):','if False:'),('bool',"isinstance(node['rank'], bool) or ",''),('intonly',"(int, float)):\n                raise GraphError('ERR_RANK'","int):\n                raise GraphError('ERR_RANK'"),('edgeidx',"'ERR_SCHEMA', edge=idx","'ERR_SCHEMA', edge=0"),('nodename',"'ERR_SCHEMA', node=node['id']","'ERR_SCHEMA'")]),
('order',KG,T,[('cyc',"    for node_id in (node.get('id') for node in nodes):\n        if has_cycle",'    for node_id in node_ids:\n        if has_cycle'),('orph',"    for node_id in (node.get('id') for node in nodes):\n        if node_id not in reachable",'    for node_id in node_ids:\n        if node_id not in reachable')]),
('breaks',R,T,[('node',"text = _one_line(node.get('text', ''))\n        _unused","text = node.get('text', '')\n        _unused"),('part',"text = _one_line(node.get('text', ''))\n        depth","text = node.get('text', '')\n        depth"),('strip',"' '.join(text.split())","text.replace('\\n',' ')")]),
('count',R,T,[('o11',"'ordered-part': 10","'ordered-part': 11"),('o9',"'ordered-part': 10","'ordered-part': 9"),('u9',"'unordered-part': 8","'unordered-part': 9"),('u7',"'unordered-part': 8","'unordered-part': 7"),('node',"'ERR_PART_COUNT', node=node.get('id')","'ERR_PART_COUNT', node='z'")]),
('expl',R,T,[('dup','        if not attributes:\n            for leaf','        if True:\n            for leaf'),('always-first','        if attributes:\n            for leaf','        if True:\n            for leaf'),('always-first-only',None,None)]),
('width',R,T,[('norule',"if rule in TEXT_RULES:",'if False:'),('r9',"{'R9', ","{"),('r12',"'R12', ",""),('r13',"'R13', ",""),('r14',"'R14', ",""),('r15',", 'R15'",""),('line1','line_nodes[lineno - 1], detail=f\'{rule}','line_nodes[-1], detail=f\'{rule}'),('partmap',"        line_nodes.extend([node_id] * (len(lines) - len(line_nodes)))\n\n        # Render children of this part","        # Render children of this part"),('nodemap',"        line_nodes.extend([node_id] * (len(lines) - len(line_nodes)))\n\n        # Render children (all","        line_nodes.append(node_id)\n\n        # Render children (all"),('width','lint_text(output, width=64)','lint_text(output)'),('w120','lint_text(output, width=64)','lint_text(output, width=120)'),('levels',"for level in ('skim', 'standard', 'deep'):\n                render","for level in ('skim',):\n                render"),('nodeep',"for level in ('skim', 'standard', 'deep'):\n                render","for level in ('skim','standard'):\n                render")]),
('plugin',D+'scripts/validate_plugin.sh',D+'tests/test_validate_plugin.py',[('never','grep -qi "passed with warnings"','grep -qi "zzz"'),('any','grep -qi "passed with warnings"','grep -qi "warning"')]),
]
for d,f,t,ms in M:
    p=pathlib.Path(d)/f; o=p.read_text(encoding='utf-8')
    try:
        for n,a,b in ms:
            if a is None:
                x=o.replace('        if not attributes:\n            for leaf','        if False:\n            for leaf').replace('        if attributes:\n            for leaf','        if True:\n            for leaf')
            else:
                if a not in o: print('BAD',d,n); continue
                x=o.replace(a,b,1)
            p.write_text(x,encoding='utf-8')
            rc=subprocess.run(['../../venv/bin/python','-m','pytest','-q','-x','-p','no:cacheprovider',t],cwd=d,capture_output=True).returncode
            print('killed' if rc==1 else f'SURVIVED rc={rc}',d,n)
    finally: p.write_text(o,encoding='utf-8')
