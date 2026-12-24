import sys,importlib.util
def L(d):
    s=importlib.util.spec_from_file_location('lo_'+d,f'/tmp/claude-0/s/571407015101/scratchpad/claims/qr/{d}/skills/structured-gist/tests/lint_outline.py'); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
O,N=L('dev'),L('ll')
up=[chr(65+i) for i in range(26)]; R=['I','II','III','IV','V','VI','VII','VIII','IX','X']
def blk(rows,head='- Top',ind='    '): return head+'\n'+''.join(f'{ind}{m}. item {k}\n' for k,m in enumerate(rows))
F=lambda s:'```text\n'+s+'```\n'
low=[c.lower() for c in up]
C={
'A-Z':F(blk(up)),'a-j under attr':F('- Top\n    ▸ Attr\n'+''.join(f'        {c}. it\n' for c in low[:10])),
'a-z under attr':F('- Top\n    ▸ Attr\n'+''.join(f'        {c}. it\n' for c in low)),
'starts H':F(blk(['H','I','J'])),'starts U':F(blk(['U','V','W','X','Y'])),
'romans after A-H other parent':F(blk(up[:8])+blk(R,'- Two')),
'romans after A-H, attr parents':F('- T\n    ▸ One\n'+''.join(f'        {c}. it\n' for c in low[:8])+'    ▸ Two\n'+''.join(f'        {c.lower()}. it\n' for c in R)),
'nested roman in H':F(blk(up[:8])+''.join(f'        {c.lower()}. sub\n' for c in R[:3])+'    I. next\n    J. next\n'),
'nested letters a-h in H then I':F(blk(up[:8])+''.join(f'        {c}. sub\n' for c in low[:9])+'    I. next\n'),
'arrow between H and I':F(blk(up[:8])+'        ↪ note\n    I. next\n    J. next\n'),
'wrapped between':F('- Top\n'+''.join(f'    {m}. item that is\n    wrapped here\n' for m in up[:10])),
'two fences':F(blk(up[:8]))+'\ntext\n\n'+F(blk(R)),
'two outlines one fence, 2nd starts roman depth1 no parent':F(blk(up[:8])+'- Two\n    I. a\n    II. b\n'),
'inline 2sp':blk(up[:10],ind='  '),
'responsive letter list':'- **Top**\n'+''.join(f'  - {m}. item\n' for m in up[:10]),
'responsive roman':'- **Top**\n'+''.join(f'  - {m}. item\n' for m in R),
'responsive bold label':'- **Top**\n'+''.join(f'  - **{m}. item**\n' for m in up[:10]),
'REAL MIX A-H then I II III':F(blk(up[:8]+['I','II','III'])),
'REAL MIX A-H I then II':F(blk(up[:9]+['II'])),
'REAL MIX A I':F(blk(['A','I'])),'REAL MIX I A':F(blk(['I','A','B'])),
'REAL MIX H V':F(blk(['H','V'])),'REAL MIX A..H, X':F(blk(up[:8]+['X'])),
'REAL MIX H, III, I':F(blk(['H','III','I'])),'REAL MIX roman list with letters at start: H I II':F(blk(['H','I','II'])),
'case h then I':F(blk(['h','I'])),'gap A-H,J':F(blk(up[:8]+['J'])),
'H then I only (2 items)':F(blk(['H','I'])),'I repeated: H I I':F(blk(['H','I','I'])),
'depth-1 romans after depth-1 H, across arrow parent':F('- T\n    H. x\n- U\n    I. y\n    II. z\n'),
'wrap line starts "I. "':F('- Top\n    ↪ see part H. or part\n    I. of the text\n'),
}
for k,t in C.items():
    a,b=O.lint_text(t),N.lint_text(t); r=lambda v:[(x[0],x[1]) for x in v][:3]
    print('same ' if a==b else 'DIFF ',k,len(a),r(a),'->',len(b),r(b))
