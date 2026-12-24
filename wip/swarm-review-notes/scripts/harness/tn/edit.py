def sub(p, pairs):
    s=open(p,encoding="utf-8").read()
    for a,b in pairs:
        assert s.count(a)==1,(p,a,s.count(a)); s=s.replace(a,b)
    open(p,"w",encoding="utf-8").write(s)
sub("text_norm.py",[
('''_CODE_SPAN = re.compile(r"`([^`]*)`")
''','''_CODE_SPAN = re.compile(r"`([^`]*)`")
# A code span on one line, closed by as many backticks as open it. A stray
# backtick or a ``` fence must not turn the text up to the next backtick, lines
# later, into "code" with literal asterisks.
_INLINE_CODE = re.compile(r"(?<!`)(`+)(?!`).+?(?<!`)\\1(?!`)")
'''),
('''_ITALIC = re.compile(r"(?<![\\w*])\\*(?![\\s*])([^*]+?)(?<!\\s)\\*(?![\\w*])")
''','''_ITALIC = re.compile(r"(?<!\\w)\\*(?!\\s)([^*]+)(?<!\\s)\\*")
'''),
('''    s = _CODE_SPAN.sub(lambda m: m[1].translate(_HIDE), s)  # `x` -> x
''','''    s = _INLINE_CODE.sub(lambda m: m[0].translate(_HIDE), s)
    s = _CODE_SPAN.sub(r"\\1", s)       # `x` -> x
'''),
('''# in the punctuation-strip set".
_EDGE_PUNCT = ".,;:!?()[]{}\\"'"
''','''# in the punctuation-strip set". "*" is in it because a clause that starts or
# ends inside bold text ("**Keep all. Delete none.**") carries half of a pair.
_EDGE_PUNCT = ".,;:!?()[]{}\\"'*"
'''),
])
sub("test_text_norm.py",[
('''    # the same letters in composed''','''    # emphasis on a part of a word
    ("Many *LLM*s fail here.", "Many LLMs fail here"),
    # a stray backtick or a fence does not turn later emphasis into code
    ("Press the ` key.\\n\\n**Never** delete logs. Run `x`.", "Never delete logs"),
    ("```\\n**Never** delete logs\\n```", "Never delete logs"),
    # a clause cut out of a longer bold or italic passage
    ("**Keep all logs. Delete none.**", "**Keep all logs."),
    ("**Keep all logs. Delete none.**", "Delete none.**"),
    ('**"It helps."** **It does not survive;** see below.', '"It helps."** **It does not survive;'),
    # the same letters in composed'''),
('''    ("f(*args, **kwargs)", "f(*args, **kwargs)"),
''','''    ("f(*args, **kwargs)", "f(*args, **kwargs)"),
    ("3 * 4 and 5 * 2", "3 * 4 and 5 * 2"),
    ("2 ** 3 and 4 ** 5", "2 ** 3 and 4 ** 5"),
    ("**a *b* c** and ***d***", "a b c and d"),
    ("*LLM*s", "LLMs"),
    (r"\\*not italic\\*", "*not italic*"),
    ("`*.md` and `*.py`", "*.md and *.py"),
    ("Press ` twice.\\n*Never* run `*.sh`.", "Press twice. Never run `*.sh`."),
    ("```\\n**bold**\\n```", "bold"),
    ("caf\\u0065\\u0301", "caf\\u00e9"),
    ("10 m\\u00b2, \\ufb01ne", "10 m\\u00b2, \\ufb01ne"),
'''),
('''def test_paraphrase_still_fails():
''','''def test_code_span_with_a_backtick_in_it_keeps_its_asterisks():
    assert "*a*" in normalize("Type `` ` *a* `` here.")


def test_paraphrase_still_fails():
'''),
])
