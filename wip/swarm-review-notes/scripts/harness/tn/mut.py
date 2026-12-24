import subprocess,sys
F="text_norm.py"
M=[('"NFC"','"NFKC"'),('unicodedata.normalize("NFC", text)','text'),('    s = _ESCAPED_STAR.sub("\\x02", s)\n',''),
('(?<!`)(`+)(?!`).+?','(?<!`)(`+)(?!`).+'),('.+?(?<!`)\\1(?!`)")','.+?(?<!`)\\1(?!`)", re.S)'),('(?<!`)(`+)(?!`).+?(?<!`)\\1(?!`)','(`)([^`]*)`'),('(?<!`)(`+)(?!`).+?(?<!`)\\1(?!`)','(`)([^`\\n]+)`'),
('m[0].translate(_HIDE)','m[0]'),('    s = s.replace("`", "")','    s = s'),
('\\*\\*(?!\\s)((?','\\*\\*((?'),('+?)(?<!\\s)\\*\\*", re.S)','+?)\\*\\*", re.S)'),('\\*\\*", re.S)','\\*\\*")'),('((?:(?!\\*\\*).)+?)','([^*]+)'),
('(?<!\\w)\\*(?!\\s)','\\*(?!\\s)'),('(?<!\\w)\\*(?!\\s)','(?<!\\w)\\*'),('([^*]+)(?<!\\s)\\*")','([^*]+)\\*")'),('([^*]+)(?<!\\s)\\*")','([^*]+)(?<!\\s)\\*(?!\\w)")'),
('{"*": "\\x02", "~": "\\x03"}','{"*": "\\x02"}'),('    s = s.translate(_UNHIDE)\n',''),('\\"\'*"','\\"\'"'),
('    s = _STRIKE.sub(r"\\1", s)','    s = s'),('    s = _MD_ESCAPE.sub(r"\\1", s)','    s = s'),('    s = _UNDERLINE.sub("", s)','    s = s'),('w.lower()','w'),('.translate(_QUOTE_MAP)','')]
sv=0
for a,b in M:
    s=open(F,encoding="utf-8").read()
    if a not in s: print("NOT FOUND",a); continue
    open(F,"w",encoding="utf-8").write(s.replace(a,b,1))
    r=subprocess.run([sys.executable,"-m","pytest","-q","-x","-p","no:cacheprovider","test_text_norm.py"],capture_output=True,text=True,timeout=60); open(F,"w",encoding="utf-8").write(s)
    if not r.returncode: sv+=1; print("SURVIVED",repr(a),"->",repr(b))
print(len(M),"mutations,",sv,"survived")
