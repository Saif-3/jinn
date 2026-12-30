"""Programming languages, regular expressions, templates, pages, shells."""

from . import part

part("tokens", "Tokenizer", "টোকেনাইজার", "Programming Language, Template Engine", "", "tokenize re shlex",
'''
def tokenize(text: str) -> list[tuple[str, str]]
Cuts the source text of a small language into (kind, text) pairs, without spaces and line ends.
Kinds: "num" (12, 3.5), "name" (letters, digits, _, not beginning with a digit), "str" (between double quotes; the text without the quotes, \\n and \\" and \\\\ inside are turned into the real character), "op".
Operators: the two-character ones == != <= >= && || come before the single ones + - * / % ( ) { } [ ] , ; = < > ! . :
A # begins a comment to the end of the line. Any other character raises ValueError.
''',
'''
assert tokenize("") == []
assert tokenize("x1 = 12+3.5") == [("name", "x1"), ("op", "="), ("num", "12"), ("op", "+"), ("num", "3.5")]
assert tokenize("a<=b==c&&!d # no\\ne") == [("name", "a"), ("op", "<="), ("name", "b"), ("op", "=="), ("name", "c"), ("op", "&&"), ("op", "!"), ("name", "d"), ("name", "e")]
assert tokenize('print("a # \\\\"b\\\\"\\\\n");') == [("name", "print"), ("op", "("), ("str", 'a # "b"\\n'), ("op", ")"), ("op", ";")]
assert [t for _, t in tokenize("{[(,)]}==!=>=<")] == ["{", "[", "(", ",", ")", "]", "}", "==", "!=", ">=", "<"]
for bad in ("a $ b", '"open'):
    try:
        tokenize(bad)
    except ValueError:
        continue
    assert False, f"{bad!r} has to raise ValueError"
''')

part("expressions", "Expression parser", "হিসাবের বাক্য বোঝা (পার্সার)", "Programming Language", "tokens", "ast eval exec compile",
'''
def parse_expression(text: str) -> tuple
def evaluate(tree: tuple, names: dict) -> value
Parses one expression into a tree: ("num", 3) (int when written without a point, else float), ("str", "x"), ("name", "x"), ("neg", tree), ("not", tree), ("bin", "+", left, right), ("call", "f", [trees]).
From weak to strong: ||, &&, then == !=, then < > <= >=, then + -, then * / %, then - and ! in front, then calls and brackets. Everything with two sides is left-associative. Anything left over or missing raises ValueError.
evaluate: "/" is true division, && and || give True or False and do not evaluate the right side when the left one decides, names come from the dict (a missing one raises NameError), a call calls the Python function that stands in the dict.
''',
'''
import random
assert parse_expression("1+2*3") == ("bin", "+", ("num", 1), ("bin", "*", ("num", 2), ("num", 3)))
assert parse_expression("8-3-2") == ("bin", "-", ("bin", "-", ("num", 8), ("num", 3)), ("num", 2))
assert parse_expression("f(x, -2)") == ("call", "f", [("name", "x"), ("neg", ("num", 2))])
r = random.Random(5)
def grow(d):
    if d == 0 or r.random() < 0.2:
        return str(r.randint(1, 9))
    return f"({grow(d-1)} {r.choice('+-*')} {grow(d-1)})" if r.random() < 0.4 else f"{grow(d-1)} {r.choice('+-*')} {grow(d-1)}"
for _ in range(150):
    said = grow(4)
    assert evaluate(parse_expression(said), {}) == eval(said), said
assert evaluate(parse_expression("a < 3 && f(a, 2) == 4 || 0 > 1"), {"a": 2, "f": lambda x, y: x * y}) is True
assert evaluate(parse_expression("1 > 2 && nowhere"), {}) is False and evaluate(parse_expression("!(1 > 2)"), {}) is True
assert evaluate(parse_expression("7 / 2 + 7 % 4"), {}) == 6.5 and evaluate(parse_expression('"a" + "b"'), {}) == "ab"
for bad in ("1 +", "(1", "1 2", "", "f(1,"):
    try:
        parse_expression(bad)
    except ValueError:
        continue
    assert False, f"{bad!r} has to raise ValueError"
''')

part("interpreter", "Interpreter of a small language", "ছোট প্রোগ্রামিং ভাষা", "Programming Language", "tokens expressions", "ast eval exec compile",
'''
def run_program(text: str) -> list
Runs a program of a small language and gives back the list of all values that it printed.
Statements: `let x = expression;`  `x = expression;` (x must exist, in this or an outer block)  `print(expression);`  `if (e) { … } else { … }` (else may be missing, `else if` is allowed)  `while (e) { … }`  `fn name(a, b) { … return expression; }`  and an expression followed by ;
Expressions are those of parse_expression. Functions may call themselves and may be called before the line on which they stand; they see their parameters, their own names and the outermost names. A function without return gives None. A block { } has names of its own. An unknown name raises NameError, wrong grammar ValueError.
''',
'''
assert run_program("print(1+2*3); print(\\"hi\\");") == [7, "hi"]
assert run_program("let i = 0; let s = 0; while (i < 5) { i = i + 1; if (i % 2 == 0) { s = s + i; } else { s = s + 100; } } print(s);") == [306]
assert run_program("fn fib(n) { if (n < 2) { return n; } return fib(n-1) + fib(n-2); } print(fib(15));") == [610]
assert run_program("print(even(10)); fn even(n) { if (n == 0) { return 1 == 1; } return odd(n - 1); } fn odd(n) { if (n == 0) { return 1 == 2; } return even(n - 1); }") == [True]
assert run_program("let x = 1; if (1 == 1) { let x = 2; print(x); } print(x);") == [2, 1]
assert run_program("let x = 1; fn f(x) { x = x + 1; return x; } print(f(5)); print(x);") == [6, 1]
assert run_program("let g = 1; fn up() { g = g + 1; } up(); up(); print(g);") == [3]
assert run_program("let a = 7; if (a > 9) { print(1); } else if (a > 5) { print(2); } else { print(3); }") == [2]
assert run_program("fn f(n) { while (1 == 1) { n = n + 1; if (n > 7) { return n; } } } print(f(1));") == [8]
for bad, kind in (("print(y);", NameError), ("let = 3;", ValueError), ("y = 3;", NameError), ("if (1 == 1) { print(1);", ValueError)):
    try:
        run_program(bad)
    except kind:
        continue
    assert False, f"{bad!r} has to raise {kind.__name__}"
''')

part("bytecode", "Compiler and stack machine", "কম্পাইলার আর স্ট্যাক মেশিন", "Programming Language, Emulator / Virtual Machine", "expressions", "ast eval exec compile dis",
'''
def compile_expression(text: str) -> list[tuple]
def run_code(code: list[tuple], names: dict) -> value
Compiles an expression (numbers, names, + - * / %, comparisons, && ||, - and ! in front) into a flat list of instructions for a stack machine, and runs it with nothing but a stack and a counter of the instruction; run_code does not call evaluate and does not call itself.
Instructions are tuples whose first item is one of: PUSH value, LOAD name, ADD, SUB, MUL, DIV, MOD, EQ, NE, LT, GT, LE, GE, NEG, NOT, JUMP to, JUMP_IF_FALSE to, POP, DUP, BOOL. “to” is the number of an instruction. A part of the text that consists only of numbers is worked out while compiling: "2*3+x" must not contain MUL.
&& and || jump over their right side when the left one decides, and give True or False.
''',
'''
import random
r = random.Random(9)
def grow(d):
    if d == 0:
        return r.choice(["x", "y", str(r.randint(1, 9))])
    return f"({grow(d-1)} {r.choice(['+', '-', '*'])} {grow(d-1)})"
for _ in range(120):
    said, names = grow(3), {"x": r.randint(-5, 5), "y": r.randint(-5, 5)}
    code = compile_expression(said)
    assert isinstance(code, list) and all(isinstance(i, tuple) and isinstance(i[0], str) for i in code), code
    assert run_code(code, names) == eval(said, dict(names)), said
assert [i[0] for i in compile_expression("2*3+x")].count("MUL") == 0 and ("PUSH", 6) in compile_expression("2*3+x")
assert run_code(compile_expression("x > 0 && 10 / x > 1"), {"x": 0}) is False and run_code(compile_expression("x == 0 || 10 / x > 1"), {"x": 0}) is True
assert run_code(compile_expression("-x + !0"), {"x": 2}) == -1 and run_code(compile_expression("7 % 4 <= 3"), {}) is True
''')

part("regex", "Regular expressions", "রেগুলার এক্সপ্রেশন", "Regex Engine", "", "re fnmatch sre_parse sre_compile",
'''
def regex_full(pattern: str, text: str) -> bool
def regex_find(pattern: str, text: str) -> tuple[int, int] | None
Regular expressions with: single characters, . (any but a line end), * + ? (greedy), |, groups ( ), classes [abc] [a-z] [^0-9], \\d \\w \\s, and \\ before a special character. An empty side of | is allowed.
regex_full: does the pattern match the whole text? It has to stay quick for patterns such as (a*)*b on a long text of a's: follow all states at once (Thompson), do not go back and try.
regex_find: the first place where it matches and the longest match there, as (begin, end), else None. A bad pattern such as "(" or "*a" raises ValueError.
''',
'''
import random, re, time
cases = ["a*b", "(ab|a)(bc)?", "[a-c]+x?", "a|b|", "(a|b)*abb", "a.c", "[^a]b", "\\\\d+", "\\\\w\\\\s\\\\w", "a\\\\*", "((a)|(b))+c?", "", "[abx]*[^bc]"]
r = random.Random(3)
for p in cases:
    for _ in range(160):
        t = "".join(r.choice("abcx1 *\\n" if r.random() < 0.3 else "abc") for _ in range(r.randint(0, 7)))
        assert regex_full(p, t) == bool(re.fullmatch(p, t)), (p, t)
began = time.time()
assert regex_full("(a*)*b", "a" * 3000) is False and regex_full("(a|aa)+", "a" * 2000) is True
assert time.time() - began < 8, "too slow: it tries the ways one after the other"
assert regex_find("b+", "aabbbab") == (2, 5) and regex_find("x", "abc") is None and regex_find("a|ab", "xab") == (1, 3) and regex_find("\\\\d+", "no 42!") == (3, 5)
for bad in ("(", "*a", "[ab", "a)"):
    try:
        regex_full(bad, "a")
    except ValueError:
        continue
    assert False, f"{bad!r} has to raise ValueError"
''')

part("json_reader", "JSON reader and writer", "JSON পড়া আর লেখা", "Web Server, Database, Command-Line Tool", "", "json ast eval",
'''
def json_read(text: str) -> value
def json_write(value) -> str
Reads and writes JSON completely: objects, arrays, strings with all escapes (\\n \\t \\" \\\\ \\/ \\b \\f \\r \\uXXXX, also pairs for characters beyond \\uFFFF), numbers (int without point and exponent, else float), true, false, null. Anything after the value, a comma too many or a missing sign raises ValueError.
json_write writes without spaces, leaves letters of other languages as they are, and escapes " \\ and everything below U+0020.
''',
'''
import json, random
r = random.Random(4)
def grow(d):
    k = r.randint(0, 7 if d else 4)
    if k == 0: return None
    if k == 1: return r.choice([True, False])
    if k == 2: return r.randint(-9999, 9999)
    if k == 3: return round(r.uniform(-50, 50), 4)
    if k == 4: return "".join(r.choice('ab "\\\\/\\n\\tকখ😀\\x01') for _ in range(r.randint(0, 6)))
    if k < 7: return [grow(d - 1) for _ in range(r.randint(0, 4))]
    return {f"k{i}{r.choice('অb ')}": grow(d - 1) for i in range(r.randint(0, 4))}
for _ in range(250):
    v = grow(3)
    for text in (json.dumps(v), json.dumps(v, indent=2, ensure_ascii=False)):
        assert json_read(text) == v, text
    assert json.loads(json_write(v)) == v, v
assert json_write({"a": [1, None, True, "ক"]}) == '{"a":[1,null,true,"ক"]}' and json_read("-1.5e3") == -1500.0 and type(json_read("12")) is int
for bad in ("[1,]", "{'a':1}", "[1 2]", "tru", '{"a" 1}', "1 2", '"a', "", "01"):
    try:
        json_read(bad)
    except ValueError:
        continue
    assert False, f"{bad!r} has to raise ValueError"
''')

part("template", "Template engine", "টেমপ্লেট ইঞ্জিন", "Template Engine", "expressions", "jinja2 string eval exec",
'''
def render(template: str, names: dict) -> str
{{ expression }} is replaced by its value, with & < > " ' escaped for HTML (&amp; &lt; &gt; &quot; &#39;); {{ expression | raw }} is not escaped. {% if e %} … {% else %} … {% end %} (else may be missing) and {% for x in e %} … {% end %} may stand inside each other; in a for, x is the element and `index` counts from 0, and outside of it the names are as before. Everything else stays as it is, letter by letter. A missing {% end %} or one too many raises ValueError.
''',
'''
assert render("Hello {{ name }}!", {"name": "<b>\\"A&B'"}) == "Hello &lt;b&gt;&quot;A&amp;B&#39;!"
assert render("{{ x | raw }}{{ 2*3 }}", {"x": "<i>"}) == "<i>6"
assert render("{% for x in rows %}{{ index }}:{{ x }}{% if x > 2 %}!{% else %}.{% end %} {% end %}", {"rows": [1, 3]}) == "0:1. 1:3! "
assert render("{% for r in m %}{% for x in r %}{{ x }}{{ index }},{% end %};{% end %}", {"m": [[5, 6], [7]]}) == "50,61,;70,;"
assert render("{% if a %}y{% end %}\\n {x} % ", {"a": False}) == "\\n {x} % "
assert render("{% for x in l %}{{x}}{% end %}{{x}}", {"l": [1, 2], "x": 9}) == "129" and render("{% for x in l %}a{% end %}", {"l": []}) == ""
for bad in ("{% if a %}x", "x{% end %}"):
    try:
        render(bad, {"a": True})
    except ValueError:
        continue
    assert False, f"{bad!r} has to raise ValueError"
''')

part("html_tree", "HTML into a tree", "HTML থেকে গাছ", "Web Browser, Front-end Framework / Library", "", "html xml bs4 lxml re",
'''
def parse_html(text: str) -> dict
def text_of(node: dict) -> str
A node is {"tag": "div", "attrs": {"class": "a"}, "children": [nodes and strings]}; the root has the tag "#root". Tags and names of attributes in small letters; values with ", with ' or without any sign; an attribute without a value has "". <br> <img> <input> <hr> <meta> <link> have no children and no end tag. Comments and <!doctype …> are left out. &amp; &lt; &gt; &quot; &#39; are turned into their characters, in texts and values. An end tag closes everything up to the tag that it fits; one that fits nothing is left out; what is still open at the end is closed. A string that consists only of spaces and line ends is left out.
text_of joins all strings below a node, in their order, without anything between them.
''',
'''
t = parse_html("<!doctype html><DIV class='a b' ID=x hidden><p>Hi &amp; <b>you</b></p><br><!-- no --><img src=\\"q.png\\"/> </DIV>")
assert t["tag"] == "#root" and len(t["children"]) == 1
d = t["children"][0]
assert d["tag"] == "div" and d["attrs"] == {"class": "a b", "id": "x", "hidden": ""} and [c["tag"] for c in d["children"]] == ["p", "br", "img"]
assert d["children"][0]["children"][0] == "Hi & " and d["children"][0]["children"][1] == {"tag": "b", "attrs": {}, "children": ["you"]}
assert d["children"][2]["attrs"] == {"src": "q.png"} and text_of(t) == "Hi & you"
t = parse_html("<ul><li>1<li>2</ul></b><i>x")
assert t["children"][0]["tag"] == "ul" and t["children"][-1] == {"tag": "i", "attrs": {}, "children": ["x"]} and text_of(t) == "12x"
assert parse_html("") == {"tag": "#root", "attrs": {}, "children": []} and parse_html("a < b")["tag"] == "#root"
''')

part("css_select", "CSS selectors", "CSS সিলেক্টর", "Web Browser", "html_tree", "bs4 lxml re",
'''
def select(root: dict, selector: str) -> list[dict]
The nodes of a tree of parse_html that a selector means, in the order in which they stand in the page. tag, #id, .class, [name], [name=value], * and any of them together without a space (p.big#x); a space means anywhere below, > means directly below; a comma means either.
''',
'''
t = parse_html("<div id=a class='box big'><p class=big>1</p><section><p>2</p><p class='big red' data-x=7>3</p></section></div><p>4</p>")
say = lambda s: [text_of(n) for n in select(t, s)]
assert say("p") == ["1", "2", "3", "4"] and say(".big") == ["123", "1", "3"] and say("div p") == ["1", "2", "3"]
assert say("div > p") == ["1"] and say("#a section > p.big") == ["3"] and say("p.red, section") == ["23", "3"] and say("[data-x]") == ["3"]
assert say("nothing") == [] and say("[data-x=7]") == ["3"]
assert say("[data-x=8]") == [] and say("div>section>*") == ["2", "3"] and say("div.big.box p.big") == ["1", "3"]
''')

part("page_layout", "Laying out a page", "পেজ সাজানো (লেআউট)", "Web Browser", "html_tree", "",
'''
def layout(root: dict, width: int) -> list[tuple[str, int, int, int, int]]
Block layout with letters of a fixed size: each letter is 1 wide, each line 1 high. Gives (tag, x, y, w, h) for every element of the tree except the root, parents before their children, in the order of the page.
All elements are blocks: a child stands below the one before it, over the whole inner width of its parent. The attributes pad and margin are whole numbers (0 if missing): margin is empty room around the box on all four sides (margins do not collapse), pad is room inside. A text is broken between words into lines of the inner width (spaces and line ends count as one space, a longer word stands alone on its line and does not make the box wider). The height of a box is its pads and what is in it; the root begins at 0, 0 and has the width given.
''',
'''
t = parse_html("<a>one two three</a><b pad=1 margin=2><c>hi</c><d margin=1>aa bb</d></b>")
assert layout(t, 8) == [("a", 0, 0, 8, 2), ("b", 2, 4, 4, 7), ("c", 3, 5, 2, 1), ("d", 4, 7, 0, 2)]
assert layout(parse_html("<p>aaaa bb</p>"), 3) == [("p", 0, 0, 3, 2)]
assert layout(parse_html("<x pad=1><y pad=1>a b</y></x><z></z>"), 10) == [("x", 0, 0, 10, 5), ("y", 1, 1, 8, 3), ("z", 0, 5, 10, 0)]
assert layout(parse_html("<m margin=1>k</m><m margin=1>k</m>"), 5) == [("m", 1, 1, 3, 1), ("m", 1, 4, 3, 1)]
''')

part("vdom", "Finding what changed in a page", "পেজের বদল খোঁজা (virtual DOM)", "Front-end Framework / Library", "", "copy difflib",
'''
def h(tag: str, attrs: dict | None = None, *children) -> dict   (gives {"tag", "attrs", "children"}; children are nodes or strings)
def diff(old, new) -> list[tuple]
def patch(node, changes: list[tuple])
diff finds small changes that make the old tree into the new one: ("text", path, new string), ("attr", path, name, value), ("no_attr", path, name), ("replace", path, node), ("add", path of the parent, index, node), ("remove", path of the parent, index). A path is a tuple of indexes of children, () is the root. The changes are carried out one after the other, so each path fits the tree as it is by then. patch gives back the new tree and leaves the old one untouched.
Children whose attrs hold the same "key" are the same thing: taking one out of the middle of a list is ONE remove, and putting one in front is ONE add. Equal trees give [].
''',
'''
import copy, random
r = random.Random(8)
def grow(d):
    if d == 0 or r.random() < 0.25: return r.choice(["a", "b", "c"])
    return h(r.choice(["p", "q"]), {k: r.randint(0, 2) for k in "xy" if r.random() < 0.5}, *[grow(d - 1) for _ in range(r.randint(0, 3))])
for _ in range(300):
    a, b = h("r", None, grow(3), grow(2)), h("r", None, *[grow(3) for _ in range(r.randint(0, 3))])
    kept = copy.deepcopy(a)
    assert patch(a, diff(a, b)) == b and a == kept
    assert diff(b, copy.deepcopy(b)) == []
row = lambda k: h("li", {"key": k}, f"row {k}")
full = h("ul", {}, *[row(k) for k in "abcdef"])
assert diff(full, h("ul", {}, *[row(k) for k in "abdef"])) == [("remove", (), 2)]
assert len(diff(full, h("ul", {}, *[row(k) for k in "zabcdef"]))) == 1 and diff(h("p", {}, "1"), h("p", {}, "2")) == [("text", (0,), "2")]
assert diff(h("p", {"x": 1, "y": 2}), h("p", {"x": 3})) in ([("attr", (), "x", 3), ("no_attr", (), "y")], [("no_attr", (), "y"), ("attr", (), "x", 3)])
''')

part("shell_line", "Reading a command line", "কমান্ড লাইন বোঝা", "Shell, Command-Line Tool", "", "shlex re subprocess",
'''
def read_line(line: str, env: dict) -> list[dict]
Reads one line of a shell into the commands of its pipe: [{"words": [...], "in": None or file, "out": None or file, "append": bool}, …].
Words are parted by spaces and tabs. '…' keeps everything as it is; "…" keeps spaces, but $NAME and ${NAME} are filled in and \\" \\\\ \\$ mean the character; outside, \\ takes the next character as it is. Parts that touch are one word: a"b c"'d' is ab cd. A missing name is empty, and an unquoted word that becomes empty because of it is left out, "" stays as an empty word. | < > >> work also without spaces around them. An open quote, an empty command between pipes or a missing file raises ValueError. An empty line gives [].
''',
'''
one = lambda *w, **m: {"words": list(w), "in": None, "out": None, "append": False} | m
E = {"HOME": "/h", "A": "x y", "N": ""}
assert read_line("", E) == [] and read_line("ls  -l\\t/tmp", E) == [one("ls", "-l", "/tmp")]
assert read_line("echo a\\"b c\\"'d $A' \\"$A\\" ${HOME}/z", E) == [one("echo", "ab cd $A", "x y", "/h/z")]
assert read_line("cat<in.txt|sort -r>>'my out'", E) == [one("cat", **{"in": "in.txt"}), one("sort", "-r", out="my out", append=True)]
assert read_line('p "" $N $NO \\\\| "\\\\"\\\\$A"', E) == [one("p", "", "|", '"$A')]
assert read_line("a > b < c", E) == [one("a", **{"in": "c", "out": "b"})]
for bad in ("echo 'a", "a | | b", "a >", "| a", 'x "y'):
    try:
        read_line(bad, E)
    except ValueError:
        continue
    assert False, f"{bad!r} has to raise ValueError"
''')

part("options", "Options of a command", "কমান্ডের অপশন", "Command-Line Tool", "", "argparse getopt optparse click",
'''
def read_options(rules: dict, words: list[str]) -> dict
rules: {"verbose": {"short": "v", "type": bool}, "count": {"short": "n", "type": int, "default": 1}, "name": {"type": str, "required": True}, "tag": {"type": str, "many": True}}; short, default, required, many may be missing.
Understands --count 3, --count=3, -n 3, -n3, -v, --verbose, --no-verbose, several short ones together (-vn3), and -- after which everything is a plain word. Gives {every name: value, "rest": [plain words]}; a bool that was not named is False, "many" gives a list, anything else without a value is its default or None. An unknown option, a missing value, a wrong number or a missing required one raises ValueError whose text names the option.
''',
'''
R = {"verbose": {"short": "v", "type": bool}, "count": {"short": "n", "type": int, "default": 1}, "name": {"type": str}, "tag": {"short": "t", "type": str, "many": True}}
base = {"verbose": False, "count": 1, "name": None, "tag": [], "rest": []}
assert read_options(R, []) == base and read_options(R, ["a", "-v", "b"]) == base | {"verbose": True, "rest": ["a", "b"]}
assert read_options(R, ["--count=3", "--name", "x y", "-tq", "-t", "w"]) == base | {"count": 3, "name": "x y", "tag": ["q", "w"]}
assert read_options(R, ["-vn12", "--", "-v", "--x"]) == base | {"verbose": True, "count": 12, "rest": ["-v", "--x"]}
assert read_options(R, ["-v", "--no-verbose", "-n", "-4"]) == base | {"count": -4}
for bad, word in ((["--zip"], "zip"), (["-n"], "n"), (["--count", "two"], "count"), (["-q"], "q")):
    try:
        read_options(R, bad)
    except ValueError as exc:
        assert word in str(exc), exc
        continue
    assert False, f"{bad} has to raise ValueError"
try:
    read_options({"to": {"type": str, "required": True}}, [])
    assert False, "a missing required option has to raise ValueError"
except ValueError as exc:
    assert "to" in str(exc)
''')

part("text_buffer", "Text of an editor, with undo", "এডিটরের টেক্সট আর আনডু", "Text Editor", "", "",
'''
class TextBuffer:
    TextBuffer(text=""), .insert(at, text), .delete(at, count), .text() -> str, .undo() -> bool, .redo() -> bool, .line(n) -> str, .place(at) -> (line, column), .find(what, start=0) -> int
Keeps a text as pieces of two unchanging strings (the first text, and one to which everything typed is added), so that an insertion does not copy the whole text. Lines and columns count from 0; line(n) comes without its line end; find gives -1 when there is nothing. Typing letters one behind the other, each at the end of the one before, is ONE step for undo, until a line end was typed or something else was done. A new change after undo throws redo away. undo and redo give False when there is nothing. A place outside of the text raises IndexError.
''',
'''
import random, time
r = random.Random(6)
b, real, past = TextBuffer("abc\\ndef"), "abc\\ndef", []
for _ in range(400):
    past.append(real)
    at = r.randint(0, len(real))
    if r.random() < 0.6:
        new = r.choice(["xy", "\\n\\n", "কখ", "hello"])
        b.insert(at, new); real = real[:at] + new + real[at:]
    elif at < len(real):
        n = r.randint(1, min(4, len(real) - at))
        b.delete(at, n); real = real[:at] + real[at + n:]
    else:
        past.pop()
    assert b.text() == real
lines = real.split("\\n")
assert b.line(1) == lines[1] and b.place(len(lines[0]) + 1) == (1, 0) and b.find("hello") == real.find("hello") and b.find("nowhere") == -1
for was in reversed(past[-50:]):
    assert b.undo() and b.text() == was
for _ in range(50):
    assert b.redo()
assert b.text() == real and not b.redo()
t = TextBuffer()
for i, c in enumerate("word"):
    t.insert(i, c)
assert t.undo() and t.text() == "" and not t.undo() and t.redo() and t.text() == "word"
t.insert(4, "\\n"); t.insert(5, "x"); assert t.undo() and t.text() == "word\\n"
t.insert(0, "Q"); assert not t.redo()
try:
    t.insert(99, "x")
    assert False, "a place outside has to raise IndexError"
except IndexError:
    pass
''')
