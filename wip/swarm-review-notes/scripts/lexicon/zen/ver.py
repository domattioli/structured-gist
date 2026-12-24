import sys; sys.path.insert(0,sys.argv[1])
from tools.check_zenodo_concept import normal_version as n
try:
    from packaging.version import Version, InvalidVersion
except ImportError: Version=None
import itertools
bad=0; tot=0
for rel in ("0.13.0","1.0","v0.13.0","0.13.0.0","00.1.0"):
  for pre in ("","-beta","b1","-beta.2","rc1","-rc.1","_alpha3",".pre","c2","-preview.4","a"):
    for post in ("","-1",".post1","-post1","r2","-rev.3",".post"):
      for dev in ("",".dev0","dev3","-dev"):
        for loc in ("",):
          s=rel+pre+post+dev+loc; tot+=1
          if not Version: continue
          try: w=str(Version(s))
          except InvalidVersion: w=None
          if w!=n(s):
              bad+=1
              if bad<14: print(repr(s),"tool",repr(n(s)),"packaging",repr(w))
print("compared",tot,"differ",bad, "packaging" if Version else "no packaging")
print(n("0.12.0-1"), n("0.12.0.post1"), n("0.12"), n("0.12.0"), n("vnext"))
