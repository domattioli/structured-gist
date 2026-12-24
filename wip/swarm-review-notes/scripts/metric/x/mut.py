import subprocess,sys,pathlib
B='skills/structured-gist/benchmarks/'; P=B+'semantic-compression/scoring/'
PY='venv/bin/python'
M=[
('linkage',P+'structural_linkage.py',P+'test_structural_linkage.py',[
 ('roman-any','X{0,3}(?:IX|IV|V?I{1,3}|V|X)|','[IVXLCDM]+|'),
 ('roman-any-lower','|x{0,3}(?:ix|iv|v?i{1,3}|v|x))','|[ivxlcdm]+)'),
 ('letter-any','(?P<marker>[A-Za-z])','(?P<marker>[A-Za-z]+)'),
 ('letter-two','(?P<marker>[A-Za-z])','(?P<marker>[A-Za-z]{1,2})'),
 ('letter-upper-only','(?P<marker>[A-Za-z])','(?P<marker>[A-Z])'),
 ('no-iv','IX|IV|','IX|'),('no-ix','x{0,3}(?:ix|','x{0,3}(?:'),('no-x-prefix','X{0,3}(?:','(?:'),
 ('no-ambig-A','if marker in {"A", "a"}:','if False:'),('no-ambig-I','elif marker in {"I", "i"}:','elif False:'),
]),
('tables',P+'findability.py',P+'test_findability.py '+P+'test_score_reports.py',[
 ('prefix-again','uid in judged_level.get("relations", {})','uid.startswith("r")'),
 ('always-fact','return "relation" if uid in judged_level.get("relations", {}) else "fact"','return "fact"'),
 ('fact-wins','uid in judged_level.get("relations", {})','uid not in judged_level.get("facts", {})'),
 ('pipes','\\\\|R\\\\|','|R|')]),
('tables',P+'spr.py',P+'test_spr.py '+P+'test_score_reports.py',[
 ('sep10','"|---" * 11','"|---" * 10'),('sep12','"|---" * 11','"|---" * 12'),('no-warn','print(f"WARNING','str(f"WARNING'),('no-parents','parents=True, ',''),
]),
('tables',P+'wording_fidelity.py',P+'test_wording_fidelity.py',[('no-needs','"needs operator", ',''),('extra','"needs operator", ','"needs operator", "zzz", ')]),
('tools',B+'compare_corpus.py',B+'test_report_tools.py',[('per_mode',"agg.get(mode, {})  #","agg.get('per_mode', {}).get(mode, {})  #"),('neg',' or min(w_ret, w_rob, w_brev) < 0',''),('nan','not abs(total - 1.0) <= 1e-9','abs(total - 1.0) > 1e-9'),('swap',"mode_agg.get('retention', {}).get('mean')","mode_agg.get('brevity', {}).get('mean')")]),
('tools',B+'content_units.py',B+'test_report_tools.py',[('nfc',"unicodedata.normalize('NFC', text).lower()","text.lower()"),('nfd',"unicodedata.normalize('NFC', text).lower()","unicodedata.normalize('NFD', text).lower()")]),
('tools',B+'cost_report.py',B+'test_report_tools.py',[('zero','        return None\n','        return 0.0\n'),('no-filter'," if r['render_ms'] is not None]"," ]"),('falsy',"if r['render_ms'] is not None]","if r['render_ms']]"),('slash','os.path.abspath(args.renderings)','args.renderings'),('failcount','len(records) - len(render_times)','0'),
 ('nomean','mean(render_times) if render_times else None','mean(render_times)'),('median','median(render_times) if render_times else None','median(render_times)'),('tbl',"'failed' if record['render_ms'] is None else","")]),
('tools',B+'score_outline.py',B+'test_report_tools.py',[('dup','if label in outlines:','if False:'),('neg',' or min(w_ret, w_rob, w_brev) < 0',''),('nan','not abs(total - 1.0) <= 1e-9','abs(total - 1.0) > 1e-9')]),
('tools',B+'weight_sweep.py',B+'test_report_tools.py',[('nan','if not args.step > 0:','if args.step <= 0:'),('zero','if not args.step > 0:','if not args.step >= 0:')]),
]
for d,f,t,ms in M:
    p=pathlib.Path(d)/f; o=p.read_text(encoding='utf-8')
    try:
        for n,a,b in ms:
            if a not in o: print('BAD',f.split('/')[-1],n); continue
            p.write_text(o.replace(a,b,1),encoding='utf-8')
            try: rc=subprocess.run(['../'+PY,'-m','pytest','-q','-x','-p','no:cacheprovider',*t.split()],cwd=d,capture_output=True,timeout=60).returncode
            except subprocess.TimeoutExpired: rc=1
            print('killed  ' if rc==1 else f'SURVIVED rc={rc}',f.split('/')[-1],n)
    finally: p.write_text(o,encoding='utf-8')
