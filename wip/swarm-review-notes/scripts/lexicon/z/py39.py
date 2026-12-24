import ast,sys,re
from pathlib import Path
for f in sys.argv[1:]:
    s=Path(f).read_text(); t=ast.parse(s,feature_version=(3,9)); fut="annotations" in s and "from __future__ import annotations" in s
    ann=[]
    for n in ast.walk(t):
        if isinstance(n,(ast.Match if hasattr(ast,"Match") else ())): ann.append(("match",n.lineno))
        xs=[]
        if isinstance(n,ast.arg) and n.annotation: xs=[n.annotation]
        if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.returns: xs=[n.returns]
        if isinstance(n,ast.AnnAssign): xs=[n.annotation]
        for a in xs:
            for b in ast.walk(a):
                if isinstance(b,ast.BinOp) and isinstance(b.op,ast.BitOr) and not fut: ann.append(("X|Y annotation",b.lineno))
        if isinstance(n,ast.Call):
            nm=n.func.attr if isinstance(n.func,ast.Attribute) else getattr(n.func,"id","")
            kw={k.arg for k in n.keywords}
            if nm=="zip" and "strict" in kw: ann.append(("zip strict",n.lineno))
            if nm=="dataclass" and kw&{"slots","kw_only"}: ann.append(("dataclass slots",n.lineno))
            if nm in("pairwise","batched","bit_count","anext","aiter","entry_points","walk","hardlink_to","file_digest","removeprefix_"): ann.append((nm,n.lineno))
            if nm in("write_text",) and "newline" in kw: ann.append(("write_text newline (3.10)",n.lineno))
            if nm=="extractall" and "filter" in kw: ann.append(("extractall filter",n.lineno))
        if isinstance(n,(ast.Import,ast.ImportFrom)):
            m=[a.name for a in n.names]+[getattr(n,"module","") or ""]
            if any(x.split(".")[0] in("tomllib",) for x in m): ann.append(("tomllib",n.lineno))
        if isinstance(n,ast.Attribute) and n.attr in("UTC","StrEnum","KW_ONLY","TypeAlias","ParamSpec"): ann.append((n.attr,n.lineno))
        if isinstance(n,ast.With) and False: pass
    print(f.split("structured-gist/",1)[-1][-80:],"ok" if not ann else ann)
