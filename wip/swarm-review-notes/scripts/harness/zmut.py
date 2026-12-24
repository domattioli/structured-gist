import subprocess,sys
C,D="tools/check_zenodo_concept.py","tools/zenodo_deposit.py"
M=[(C,"range(1, MAX_PAGES + 1)","range(1, MAX_PAGES + 1, 2)"),(C,"range(1, MAX_PAGES + 1)","range(1, 3)"),(C,"range(1, MAX_PAGES + 1)","range(2, MAX_PAGES + 1)"),
(C,"        if not hits:\n","        if len(hits) < PAGE_SIZE:\n"),(C,"        if not new:\n            raise","        if not new:\n            return\n            raise"),
(C,"        yield from new\n    raise","        yield from new\n    return\n    raise"),(C,"        if not new:","        if len(new) < len(hits):"),
(C,'.lower().lstrip("v")','.lstrip("v")'),(C,'    if bare_post or post:','    if post:'),(C,'int(pre_n or 0)','int(pre_n or 1)'),(C,"version = normal_version(version)\n    for","version = version\n    for"),
(C,'return normal_version(str(hit','return (str(hit'),
(D,'_mask(exc.read().decode(errors="replace"), self.token)[:300]','exc.read().decode(errors="replace")[:300]'),(D,'_mask(exc.read().decode(errors="replace"), self.token)[:300]','_mask(exc.read().decode(errors="replace")[:300], self.token)'),
(D,"{_mask(_describe(exc), token)}","{_describe(exc)}"),(D,"        elif draft_url is None:","        elif False:"),(D,"want = normal_version(version)","want = version"),
(D,"if normal_version(str(meta.get(\"version\", \"\"))) != normal_version(version)","if str(meta.get(\"version\", \"\")) != version"),(D,"len(token) >= 8","len(token) >= 80")]
for f,a,b in M:
    s=open(f).read(); assert s.count(a)==1,(a,s.count(a)); open(f,"w").write(s.replace(a,b))
    r=subprocess.run([sys.executable,"-m","pytest","-q","-x","-p","no:cacheprovider","tests"],capture_output=True,text=True,timeout=120); open(f,"w").write(s)
    print("killed  " if r.returncode else "SURVIVED",repr(b[:70]))
