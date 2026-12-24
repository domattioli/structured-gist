import subprocess,sys,pathlib
D=pathlib.Path(sys.argv[1]); f=D/sys.argv[2]; t=sys.argv[3].split(); orig=f.read_text(encoding='utf-8')
exec(open(sys.argv[4],encoding='utf-8').read())
try:
    for name,a,b in MUT:
        assert orig.count(a)>=1,(name,orig.count(a)); f.write_text(orig.replace(a,b,1),encoding='utf-8')
        r=subprocess.run([sys.executable,'-m','pytest','-q','-x',*t],cwd=D,capture_output=True,text=True)
        print('killed  ' if r.returncode!=0 else 'SURVIVED',name)
finally: f.write_text(orig,encoding='utf-8')
