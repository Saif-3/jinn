"""Databases, version control, finding, packing, networks, ledgers."""

from . import part

part("heap", "Priority queue", "অগ্রাধিকারের সারি (হিপ)", "Operating System, Distributed Systems", "", "heapq bisect queue sorted sort",
'''
class Heap:
    Heap(items=()), .push(item), .pop() -> smallest item, .peek() -> smallest item, len(heap)
A binary heap in one list. push and pop move an item only along one branch; Heap(items) is built in linear time from the bottom. pop and peek of an empty one raise IndexError. Items are compared only with <.
''',
'''
import random
r = random.Random(1)
class Only:
    count = 0
    def __init__(self, v): self.v = v
    def __lt__(self, o): Only.count += 1; return self.v < o.v
for _ in range(60):
    xs = [r.randint(0, 50) for _ in range(r.randint(0, 60))]
    h = Heap(xs[: len(xs) // 2])
    for x in xs[len(xs) // 2:]: h.push(x)
    assert len(h) == len(xs) and [h.pop() for _ in xs] == sorted(xs) and len(h) == 0
h = Heap([Only(r.random()) for _ in range(4096)])
built = Only.count
assert built < 4096 * 4, "building has to be linear"
for _ in range(100): h.pop()
assert Only.count - built < 100 * 30, "pop looks at too many items"
try:
    Heap().pop()
    assert False, "an empty heap has to raise IndexError"
except IndexError:
    pass
''')

part("shortest_path", "Shortest path in a graph", "গ্রাফে সবচেয়ে ছোট পথ", "Game, Network Stack, Uncategorized", "heap", "heapq networkx",
'''
def shortest_path(graph: dict, start, goal, guess=None) -> tuple[float, list] | None
graph: {place: {neighbour: length, …}}, lengths are never negative, a neighbour need not stand as a key. Gives (length, [start, …, goal]) of a shortest path, None when there is none, (0, [start]) when start is goal. Uses the Heap of the part before (Dijkstra). guess(place), when given, never says more than the real rest of the way and makes the search look at fewer places first (A*).
def order_of(needs: dict) -> list
needs: {thing: [things that have to come before it]}. All things in an order that respects this, and among those that are free the smallest name first; a circle raises ValueError.
''',
'''
import random
r = random.Random(2)
for _ in range(120):
    n = r.randint(2, 9)
    g = {i: {j: r.randint(0, 9) for j in range(n) if j != i and r.random() < 0.35} for i in range(n)}
    far = {i: 0 if i == 0 else 1e9 for i in range(n)}
    for _ in range(n):
        for a in g:
            for b, w in g[a].items(): far[b] = min(far[b], far[a] + w)
    for goal in range(n):
        found = shortest_path(g, 0, goal)
        if far[goal] >= 1e9:
            assert found is None
        else:
            assert found[0] == far[goal] and found[1][0] == 0 and found[1][-1] == goal and sum(g[a][b] for a, b in zip(found[1], found[1][1:])) == found[0]
grid = {(x, y): {(x + a, y + b): 1 for a, b in ((0, 1), (1, 0), (0, -1), (-1, 0)) if 0 <= x + a < 30 and 0 <= y + b < 30} for x in range(30) for y in range(30)}
class Watch(dict):
    seen = set()
    def __getitem__(self, k): Watch.seen.add(k); return dict.__getitem__(self, k)
    def get(self, k, d=None): Watch.seen.add(k); return dict.get(self, k, d)
Watch.seen = set(); assert shortest_path(Watch(grid), (15, 15), (29, 15))[0] == 14; plain = len(Watch.seen)
Watch.seen = set(); assert shortest_path(Watch(grid), (15, 15), (29, 15), lambda p: abs(p[0] - 29) + abs(p[1] - 15))[0] == 14
assert len(Watch.seen) < plain / 3, "guess does not help the search"
assert shortest_path({"a": {"b": 1}}, "a", "b") == (1, ["a", "b"]) and shortest_path({"a": {}}, "a", "a") == (0, ["a"])
assert order_of({"shoes": ["socks"], "coat": ["shirt", "shoes"], "shirt": []}) == ["shirt", "socks", "shoes", "coat"]
try:
    order_of({"a": ["b"], "b": ["a"]})
    assert False, "a circle has to raise ValueError"
except ValueError:
    pass
''')

part("b_tree", "B-tree", "বি-ট্রি (ডেটাবেসের গাছ)", "Database", "", "bisect sortedcontainers sorted",
'''
class BTree:
    BTree(order=8), .put(key, value), .get(key, default=None), .remove(key) -> bool, .items(low=None, high=None) -> iterator of (key, value) in order of the keys, with low <= key < high, len(tree), .depth() -> int
A balanced tree with many keys in each node, as databases use it: a node has at most `order` children, every node but the root is at least about half full, all leaves lie at the same depth (depth of an empty tree or of a single leaf is 1). put of a known key replaces the value. items must not walk through parts of the tree that lie outside of low and high.
''',
'''
import math, random
r = random.Random(11)
for order in (3, 4, 8):
    t, real = BTree(order), {}
    for step in range(2500):
        k = r.randint(0, 600)
        if r.random() < (0.62 if step < 1500 else 0.35):
            t.put(k, step); real[k] = step
        else:
            assert t.remove(k) == (real.pop(k, None) is not None)
        if step % 250 == 0:
            assert list(t.items()) == sorted(real.items()) and len(t) == len(real)
    assert all(t.get(k, "no") == real.get(k, "no") for k in range(601))
    assert list(t.items(100, 200)) == [(k, v) for k, v in sorted(real.items()) if 100 <= k < 200] and list(t.items(high=5)) == [(k, v) for k, v in sorted(real.items()) if k < 5]
    for k in list(real): assert t.remove(k)
    assert len(t) == 0 and list(t.items()) == [] and t.depth() == 1
big = BTree(16)
for k in range(5000): big.put(k, k)
assert big.depth() <= math.ceil(math.log(5000, 8)) + 1 and list(big.items(4990)) == [(k, k) for k in range(4990, 5000)]
assert BTree(4).depth() == 1 and BTree().get("x") is None
''')

part("log_store", "Store that survives a crash", "ক্র্যাশেও টিকে থাকা স্টোর", "Database, Distributed Systems", "", "sqlite3 dbm shelve pickle",
'''
class LogStore:
    LogStore(path), .put(key: str, value: str), .get(key) -> str | None, .remove(key), .keys() -> list[str] in order, .compact(), .close()
Keeps keys and values in ONE file to which it only appends: each record carries its length and a checksum (zlib.crc32), so that a record which was only half written, or was damaged at the end of the file, is found and left out when it is opened again; everything before it is kept, and the broken end is cut off before new records are written. Keys and values may hold any letters and line ends. compact writes only what is still valid into a new file beside it and puts it in the place of the old one in one step (os.replace). After put the record has left the program (flush).
''',
'''
import os, random, tempfile
room = tempfile.mkdtemp()
path, r = os.path.join(room, "a.log"), random.Random(12)
s, real = LogStore(path), {}
for i in range(600):
    k = f"কী {r.randint(0, 40)}\\n"
    if r.random() < 0.75:
        v = "x" * r.randint(0, 40) + "\\nঅ"; s.put(k, v); real[k] = v
    else:
        s.remove(k); real.pop(k, None)
    if i % 150 == 0:
        s.close(); s = LogStore(path)
        assert s.keys() == sorted(real) and all(s.get(k) == v for k, v in real.items())
before = os.path.getsize(path); s.compact()
assert os.path.getsize(path) < before / 3 and s.keys() == sorted(real) and s.get("none") is None
s.put("last", "whole"); s.close()
whole = open(path, "rb").read()
s = LogStore(path); s.put("torn", "this one is cut"); s.close()
full = open(path, "rb").read()
for cut in (len(whole) + 1, len(whole) + 5, len(full) - 1):
    with open(path, "wb") as f: f.write(full[:cut])
    s = LogStore(path)
    assert s.get("torn") is None and s.get("last") == "whole", cut
    s.put("after", "ok"); s.close()
    s = LogStore(path); assert s.get("after") == "ok" and s.get("last") == "whole"; s.close()
with open(path, "wb") as f: f.write(full[:-3] + b"###")
s = LogStore(path); assert s.get("torn") is None and s.get("last") == "whole"; s.close()
''')

part("sql", "Small SQL database", "ছোট SQL ডেটাবেস", "Database", "expressions b_tree", "sqlite3 pandas eval exec",
'''
class Tables:
    .run(command: str) -> list[tuple]
Understands (words such as SELECT in any letter case, texts between double quotes): CREATE TABLE t (a, b, c)   INSERT INTO t VALUES (1, "x", 2.5)   SELECT a, b FROM t WHERE a > 1 && b == "x" ORDER BY a DESC LIMIT 3   SELECT * FROM t   SELECT COUNT(*) FROM t WHERE …   SELECT b, SUM(a) FROM t GROUP BY b (also COUNT(*), MIN, MAX, AVG; the groups in order of their name)   UPDATE t SET a = a + 1, b = "y" WHERE …   DELETE FROM t WHERE …
WHERE, ORDER BY, LIMIT may be missing; conditions and SET are expressions of parse_expression over the names of the columns (a single = in a condition means ==). SET works out all values from the old row. Rows come in the order in which they were put in when there is no ORDER BY; equal ones keep that order. Everything but SELECT gives []. An unknown table or column, a wrong number of values or wrong grammar raises ValueError.
''',
'''
import random, sqlite3
r, t, q = random.Random(13), Tables(), sqlite3.connect(":memory:")
t.run("CREATE TABLE p (id, name, age)"); q.execute("CREATE TABLE p (id, name, age)")
for i in range(80):
    row = (i, r.choice(["Rahim", "Karim", "সাইফ", "Mina"]), r.randint(1, 30))
    assert t.run(f'INSERT INTO p VALUES ({row[0]}, "{row[1]}", {row[2]})') == []
    q.execute("INSERT INTO p VALUES (?, ?, ?)", row)
def same(mine, theirs):
    a, b = t.run(mine), q.execute(theirs).fetchall()
    assert a == b, (mine, a[:4], b[:4])
same("SELECT * FROM p", "SELECT * FROM p")
same('select name, age from p where age > 12 && name != "Mina" order by age desc limit 7', "SELECT name, age FROM p WHERE age > 12 AND name != 'Mina' ORDER BY age DESC, id LIMIT 7")
same("SELECT COUNT(*) FROM p WHERE age % 2 = 0", "SELECT COUNT(*) FROM p WHERE age % 2 = 0")
same("SELECT name, SUM(age), COUNT(*), MIN(id), MAX(age) FROM p WHERE age < 25 GROUP BY name", "SELECT name, SUM(age), COUNT(*), MIN(id), MAX(age) FROM p WHERE age < 25 GROUP BY name ORDER BY name")
t.run('UPDATE p SET age = age + id, id = age WHERE name == "Karim"'); q.execute("UPDATE p SET age = age + id, id = age WHERE name = 'Karim'")
t.run("DELETE FROM p WHERE age > 60 || id == 3"); q.execute("DELETE FROM p WHERE age > 60 OR id = 3")
same("SELECT id, age, name FROM p ORDER BY name", "SELECT id, age, name FROM p ORDER BY name, rowid")
same("SELECT AVG(age) FROM p", "SELECT AVG(age) FROM p")
for bad in ("SELECT * FROM nowhere", "SELECT height FROM p", "INSERT INTO p VALUES (1)", "SELEC * FROM p"):
    try:
        t.run(bad)
    except ValueError:
        continue
    assert False, f"{bad!r} has to raise ValueError"
''')

part("sha1", "SHA-1 and SHA-256", "হ্যাশ (SHA-1, SHA-256)", "Git, Blockchain / Cryptocurrency, BitTorrent Client", "", "hashlib hmac _hashlib _sha1 _sha2 ssl",
'''
def sha1(data: bytes) -> str
def sha256(data: bytes) -> str
The hash of the bytes as small hexadecimal letters, worked out by the rules of the standard FIPS 180-4 with whole numbers of 32 bits. The constants of SHA-256 are worked out (the first bits of the parts behind the point of the square roots of the first 8 and the cube roots of the first 64 primes, with whole numbers and not with floats) or written down.
''',
'''
import hashlib, random
r = random.Random(14)
for n in [0, 1, 3, 55, 56, 57, 63, 64, 65, 119, 120, 128, 1000]:
    d = bytes(r.randrange(256) for _ in range(n))
    assert sha1(d) == hashlib.sha1(d).hexdigest(), f"sha1 of {n} bytes"
    assert sha256(d) == hashlib.sha256(d).hexdigest(), f"sha256 of {n} bytes"
''')

part("diff", "Difference of two texts", "দুই লেখার পার্থক্য (diff)", "Git, Text Editor", "", "difflib",
'''
def diff_lines(old: list[str], new: list[str]) -> list[tuple[str, str]]
def apply_lines(old: list[str], changes: list[tuple[str, str]]) -> list[str]
diff_lines gives (" ", line) for a line that stays, ("-", line) for one that goes, ("+", line) for one that comes, in order, with as few - and + as possible; where both stand at the same place, the - come first. It has to stay quick when two long texts differ only a little (Myers: work grows with the number of differences).
apply_lines makes the new text out of the old one and raises ValueError when the changes do not fit it.
def merge(base, mine, theirs) -> tuple[list[str], int]
Three-way merge, line by line: a change made on one side only is taken, the same change on both sides is taken once; where both changed the same place (or places that touch) differently, "<<<<<<<", my lines, "=======", their lines, ">>>>>>>" are put there. The number is how many such places there are.
''',
'''
import random, time
r = random.Random(15)
def least(a, b):
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        last, row[0] = row[0], i
        for j, y in enumerate(b, 1):
            last, row[j] = row[j], last if x == y else 1 + min(row[j], row[j - 1])
    return row[-1]
for _ in range(400):
    a, b = [[r.choice("abc") for _ in range(r.randint(0, 9))] for _ in range(2)]
    d = diff_lines(a, b)
    assert [x for s, x in d if s != "+"] == a and [x for s, x in d if s != "-"] == b and apply_lines(a, d) == b
    assert sum(s != " " for s, _ in d) == least(a, b), (a, b, d)
    assert "+-" not in "".join(s for s, _ in d)
long = [f"line {i}" for i in range(6000)]
other = long[:3000] + ["new"] + long[3001:]
began = time.time(); assert sum(s != " " for s, _ in diff_lines(long, other)) == 2 and time.time() - began < 5
base = list("abcdefg")
assert merge(base, list("abXdefg"), list("abcdeYg")) == (list("abXdeYg"), 0) and merge(base, list("abXdefg"), list("abXdefg")) == (list("abXdefg"), 0)
assert merge(base, list("abXdefg"), list("abYdefg")) == (["a", "b", "<<<<<<<", "X", "=======", "Y", ">>>>>>>", *"defg"], 1)
assert merge(base, list("abcdefgh"), list("bcdefg")) == (list("bcdefgh"), 0)
try:
    apply_lines(["x"], [("-", "y")])
    assert False, "changes that do not fit have to raise ValueError"
except ValueError:
    pass
''')

part("git_objects", "Version control", "ভার্সন কন্ট্রোল (ছোট গিট)", "Git", "sha1 diff", "git dulwich hashlib subprocess",
'''
class Repo:
    .commit(files: dict[str, bytes], message: str) -> str, .files(commit: str) -> dict[str, bytes], .log(name=None) -> list[tuple[str, str]], .branch(name), .switch(name), .merge(name) -> tuple[str | None, list[str]], .objects -> dict[str, bytes], .head -> str | None
def blob_id(data: bytes) -> str
def tree_id(files: dict[str, bytes]) -> str
Keeps every version by its content, as git does. blob_id is git's own: sha1 of b"blob " + the length + b"\\0" + data. tree_id is git's own for files directly in one folder: sha1 of b"tree " + length + b"\\0" + the entries sorted by name, each b"100644 name\\0" + the 20 raw bytes of the blob. The same content is kept once in .objects (id → bytes with the head part).
A commit knows its tree, its parents, its message and a number that counts up; files gives back the files of a commit. The first branch is "main". branch makes a new one at the present commit without switching. log gives (commit, message) from the newest back along the first parents. merge joins another branch into the present one, file by file: with the last common commit as the base, and by `merge` of the part before for text files that both changed; it gives (commit, []) , or (None, names of the files in conflict) and changes nothing. If the other one is only ahead, the branch just moves on; if there is nothing new, the present commit comes back.
''',
'''
assert blob_id(b"") == "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391" and blob_id(b"hello\\n") == "ce013625030ba8dba906f756967f9e9ca394464a"
assert tree_id({}) == "4b825dc642cb6eb9a060e54bf8d69288fbee4904"
g = Repo(); assert g.head is None and g.log() == []
a = g.commit({"x.txt": b"1\\n2\\n3\\n", "y": b"\\xff\\x00"}, "one"); n = len(g.objects)
b = g.commit({"x.txt": b"1\\n2\\n3\\n", "y": b"\\xff\\x01"}, "two")
assert len(g.objects) - n == 3 and g.files(a)["y"] == b"\\xff\\x00" and g.head == b and [m for _, m in g.log()] == ["two", "one"]
g.branch("side"); c = g.commit({"x.txt": b"1\\n2\\n3\\nmain\\n", "y": b"\\xff\\x01"}, "three")
g.switch("side"); assert g.head == b
d = g.commit({"x.txt": b"side\\n1\\n2\\n3\\n", "y": b"\\xff\\x01", "z": b"new"}, "four")
g.switch("main"); m, bad = g.merge("side")
assert bad == [] and g.files(m) == {"x.txt": b"side\\n1\\n2\\n3\\nmain\\n", "y": b"\\xff\\x01", "z": b"new"} and g.head == m and g.log()[1][0] == c
g.switch("side"); assert g.merge("main") == (m, []) and g.head == m and g.merge("main") == (m, [])
g.branch("other"); e = g.commit({"x.txt": b"A\\n"}, "five"); g.switch("other"); g.commit({"x.txt": b"B\\n"}, "six")
now = g.head; assert g.merge("side") == (None, ["x.txt"]) and g.head == now
''')

part("search_index", "Search engine", "সার্চ ইঞ্জিন", "Search Engine", "heap", "whoosh sklearn rank_bm25",
'''
class Index:
    .add(name: str, text: str), .remove(name), .search(words: str, most=10) -> list[tuple[str, float]], .phrase(words: str) -> list[str]
An inverted index: each word knows the texts and the places in them where it stands. Words are runs of letters and digits of any language (Bangla vowel signs belong to the word: a character counts when unicodedata.category begins with L, M or N), without regard to capitals. add of a known name replaces it.
search ranks by BM25 (k1 = 1.5, b = 0.75, idf = ln(1 + (N - n + 0.5) / (n + 0.5))) over the words asked for (each word once), the best first, equal ones by name; texts without any of the words do not come. The best ones are taken with the Heap of the part before. phrase: names, in order, of the texts in which the words stand directly behind each other.
''',
'''
import math
i = Index()
docs = {"a": "The cat sat on the mat", "b": "Dogs and cats. The dog sat!", "c": "আমি বাংলায় গান গাই", "d": "cat cat cat", "e": "গান শুনি"}
for n, t in docs.items(): i.add(n, t)
def score(word_lists, words, name):
    N, avg, s = len(word_lists), sum(map(len, word_lists.values())) / len(word_lists), 0
    for w in words:
        n = sum(w in l for l in word_lists.values()); f = word_lists[name].count(w)
        s += math.log(1 + (N - n + 0.5) / (n + 0.5)) * f * 2.5 / (f + 1.5 * (0.25 + 0.75 * len(word_lists[name]) / avg))
    return s
L = {"a": "the cat sat on the mat".split(), "b": "dogs and cats the dog sat".split(), "c": "আমি বাংলায় গান গাই".split(), "d": ["cat"] * 3, "e": "গান শুনি".split()}
got = i.search("CAT sat")
assert [n for n, _ in got] == sorted("abd", key=lambda n: -score(L, ["cat", "sat"], n)) and all(abs(s - score(L, ["cat", "sat"], n)) < 1e-9 for n, s in got)
assert [n for n, _ in i.search("গান")] == ["e", "c"] and i.search("গা") == [] and i.search("zebra") == [] and len(i.search("cat sat", 1)) == 1
assert i.phrase("the CAT") == ["a"] and i.phrase("sat the") == [] and i.phrase("গান গাই") == ["c"]
i.remove("d"); i.add("a", "nothing here"); assert i.search("cat") == [] and [n for n, _ in i.search("sat")] == ["b"]
''')

part("packing", "Packing and unpacking", "ফাইল ছোট করা (কম্প্রেশন)", "Uncategorized", "heap", "zlib gzip bz2 lzma heapq zipfile",
'''
def pack(data: bytes) -> bytes
def unpack(packed: bytes) -> bytes
def code_lengths(counts: dict) -> dict
Packs without loss: repetitions are found in a window (LZ77) and what is left is written with Huffman codes; what is needed for unpacking stands at the beginning. Works for every input, also b"", one byte, all the same bytes, and random bytes (which may grow by at most 600 bytes). unpack(pack(x)) == x. A text of 60,000 bytes takes less than 6 seconds each way. unpack of something damaged raises ValueError or gives another result, but never hangs.
code_lengths: {symbol: how often} → {symbol: length of its code in bits} of an optimal Huffman code (a single symbol has length 1), made with the Heap of the part before.
''',
'''
import heapq, random, time, zlib
r = random.Random(16)
for d in (b"", b"a", b"a" * 5000, bytes(range(256)), b"abcabcabcabcx", "বাংলা লেখা, বাংলা লেখা!".encode() * 30, bytes(r.randrange(256) for _ in range(3000))):
    p = pack(d)
    assert isinstance(p, bytes) and unpack(p) == d and len(p) <= len(d) + 600, len(d)
assert len(pack(b"a" * 5000)) < 700
words = [bytes(r.choice(b"etaoinshrdlu") for _ in range(r.randint(2, 7))) for _ in range(300)]
text = b" ".join(r.choice(words) for _ in range(12000))[:60000]
began = time.time(); p = pack(text); middle = time.time(); assert unpack(p) == text
assert middle - began < 9 and time.time() - middle < 9, "too slow"
assert len(p) < 1.6 * len(zlib.compress(text, 6)) + 600, (len(p), len(zlib.compress(text, 6)))
for _ in range(60):
    c = {s: r.randint(1, 40) for s in range(r.randint(2, 20))}
    l = code_lengths(c); h = list(c.values()); heapq.heapify(h); best = 0
    while len(h) > 1:
        s = heapq.heappop(h) + heapq.heappop(h); best += s; heapq.heappush(h, s)
    assert sum(c[s] * l[s] for s in c) == best and sum(2.0 ** -n for n in l.values()) <= 1
assert code_lengths({"x": 9}) == {"x": 1}
''')

part("bencode", "The language of torrents", "টরেন্টের ভাষা (bencode)", "BitTorrent Client", "sha1", "bencode bencodepy libtorrent hashlib",
'''
def bencode(value) -> bytes
def bdecode(data: bytes) -> value
def make_torrent(name: str, data: bytes, piece: int) -> bytes
def missing_pieces(torrent: bytes, have: bytes) -> list[int]
bencode: whole numbers i5e, bytes 3:abc (a str is written as UTF-8), lists l…e, dictionaries d…e with the keys (str or bytes) sorted as bytes. bdecode gives int, bytes, list and dict with bytes as keys; "i-0e", "i03e", keys out of order, something left over or a piece that is cut off raise ValueError.
make_torrent gives the bencoded {"info": {"length", "name", "piece length", "pieces"}}, where pieces holds the 20 raw bytes of the sha1 of each piece one behind the other (the last piece may be shorter). missing_pieces: the numbers of the pieces that are wrong or not wholly there in `have`.
''',
'''
import hashlib, random
assert bencode({"b": [1, -2, "ক"], "a": b"\\xff"}) == b"d1:a1:\\xff1:bli1ei-2e3:\\xe0\\xa6\\x95ee" and bencode(0) == b"i0e" and bencode([]) == b"le"
r = random.Random(17)
def grow(d):
    k = r.randint(0, 3 if d else 1)
    if k == 0: return r.randint(-999, 999)
    if k == 1: return bytes(r.randrange(256) for _ in range(r.randint(0, 12)))
    if k == 2: return [grow(d - 1) for _ in range(r.randint(0, 3))]
    return {bytes([r.randrange(97, 123) for _ in range(3)]): grow(d - 1) for _ in range(r.randint(0, 3))}
for _ in range(200):
    v = grow(3); assert bdecode(bencode(v)) == v
for bad in (b"i-0e", b"i03e", b"d1:b1:x1:a1:ye", b"i1ei2e", b"5:abc", b"l", b"", b"i5"):
    try:
        bdecode(bad)
    except ValueError:
        continue
    assert False, f"{bad!r} has to raise ValueError"
data = bytes(r.randrange(256) for _ in range(1050)); t = make_torrent("film", data, 256); info = bdecode(t)[b"info"]
assert info[b"length"] == 1050 and info[b"name"] == b"film" and info[b"piece length"] == 256
assert info[b"pieces"] == b"".join(hashlib.sha1(data[i:i + 256]).digest() for i in range(0, 1050, 256))
assert missing_pieces(t, data) == [] and missing_pieces(t, b"") == [0, 1, 2, 3, 4] and missing_pieces(t, data[:300] + b"\\0" + data[301:700]) in ([1, 2, 3, 4], [2, 3, 4])
''')

part("chain", "A chain of blocks", "ব্লকচেইন", "Blockchain / Cryptocurrency", "sha1", "hashlib",
'''
class Chain:
    Chain(zeros=2, reward=50), .send(sender, to, amount), .mine(miner) -> dict, .balance(name) -> int, .blocks -> list[dict], .valid() -> bool
def merkle_root(items: list[str]) -> str
A ledger in which nothing can be changed afterwards. merkle_root: sha256 of each text (UTF-8), then sha256 of the hexadecimal text of two neighbours put together, until one is left; with an odd number the last one is paired with itself; [] gives sha256 of b"".
The first block is there from the beginning, with no payments. mine puts the waiting payments behind a payment of `reward` from None to the miner into a new block {"number", "before", "root", "nonce", "payments", "hash"}; nonce is searched until hash, the sha256 of f"{number}|{before}|{root}|{nonce}", begins with `zeros` zeros; before is the hash of the block before ("0" for the first). send refuses with ValueError an amount that is not a whole number above 0 and one that the sender does not have, where payments that still wait are already taken off. valid checks every hash, link, root, the zeros, that only the first payment of a mined block comes out of nothing, with the right reward, and that nobody ever spent more than he had.
''',
'''
import copy, hashlib
H = lambda s: hashlib.sha256(s.encode()).hexdigest()
assert merkle_root([]) == H("") and merkle_root(["a"]) == H("a") and merkle_root(["a", "b", "c"]) == H(H(H("a") + H("b")) + H(H("c") + H("c")))
c = Chain(); assert c.valid() and len(c.blocks) == 1 and c.balance("saif") == 0
c.mine("saif"); assert c.balance("saif") == 50 and c.blocks[1]["hash"].startswith("00") and c.blocks[1]["before"] == c.blocks[0]["hash"]
c.send("saif", "rahim", 30)
for who, n in (("saif", 21), ("rahim", 1000), ("saif", 0), ("saif", -5), ("saif", 1.5)):
    try:
        c.send(who, "x", n)
    except ValueError:
        continue
    assert False, f"{who} cannot send {n}"
b = c.mine("karim"); assert (c.balance("saif"), c.balance("rahim"), c.balance("karim")) == (20, 30, 50) and c.valid()
assert b["hash"] == H(f"{b['number']}|{b['before']}|{b['root']}|{b['nonce']}") and len(b["payments"]) == 2
c.send("rahim", "saif", 5); c.mine("saif"); good = copy.deepcopy(c.blocks); assert c.valid()
def broken(change):
    c.blocks[:] = copy.deepcopy(good); change(c.blocks); bad = c.valid(); c.blocks[:] = copy.deepcopy(good); return not bad
assert broken(lambda b: b.pop(1)) and broken(lambda b: b[2].update(nonce=b[2]["nonce"] + 1)) and broken(lambda b: b[2]["payments"].pop()) and broken(lambda b: b[3].update(before="0" * 64)) and c.valid()
''')

part("http", "Requests and answers of the web", "ওয়েব সার্ভারের ভাষা (HTTP)", "Web Server, Network Stack", "", "http urllib email aiohttp flask requests",
'''
class RequestReader:
    .feed(data: bytes) -> list[dict]
def answer(status: int, body: bytes | str = b"", headers: dict | None = None) -> bytes
class Router:
    .add(method, pattern, function), .handle(request: dict) -> bytes
RequestReader takes bytes as they come from a line, cut anywhere, and gives every request that is complete: {"method", "path" (without the query, %41 and + in the query and %.. in the path turned back, UTF-8), "query": {name: value}, "headers": {small name: value}, "body": bytes}. The body is as long as Content-Length says, or comes in chunks (Transfer-Encoding: chunked). Several requests may come in one piece. A first line that is none, a wrong Content-Length or a head of more than 65536 bytes raises ValueError.
answer: b"HTTP/1.1 200 OK\\r\\n", the headers, always Content-Length, Content-Type: text/html; charset=utf-8 if none is given and the body is a str, an empty line, the body. Knows the names of 200 201 204 301 302 400 403 404 405 500. A line end in a header raises ValueError.
Router: pattern "/user/{id}/posts"; the function gets (request, **parts) and gives a str, bytes, or a finished answer of answer(…). Nothing fits: 404. The path fits but the method does not: 405. The function raises: 500, without telling why.
''',
'''
q = RequestReader()
raw = b"GET /a%20b/%E0%A6%95?x=1+2&y=%26&z HTTP/1.1\\r\\nHost: me\\r\\nX-A:  b \\r\\n\\r\\nPOST /p HTTP/1.1\\r\\ncontent-length: 5\\r\\n\\r\\nhe\\r\\nl" + b"PUT /c HTTP/1.1\\r\\nTransfer-Encoding: chunked\\r\\n\\r\\n4\\r\\nWiki\\r\\nA\\r\\n0123456789\\r\\n0\\r\\n\\r\\n"
got = []
for i in range(len(raw)): got += q.feed(raw[i:i + 1])
assert got == RequestReader().feed(raw) and len(got) == 3
assert (got[0]["method"], got[0]["path"], got[0]["query"], got[0]["headers"], got[0]["body"]) == ("GET", "/a b/ক", {"x": "1 2", "y": "&", "z": ""}, {"host": "me", "x-a": "b"}, b"")
assert got[1]["body"] == b"he\\r\\nl" and got[2]["body"] == b"Wiki0123456789"
a = answer(200, "ক"); head, body = a.split(b"\\r\\n\\r\\n"); assert body == "ক".encode() and head.startswith(b"HTTP/1.1 200 OK\\r\\n") and b"content-length: 3" in head.lower() and b"text/html; charset=utf-8" in head
s = Router(); s.add("GET", "/user/{id}/posts", lambda r, id: f"posts of {id}"); s.add("GET", "/", lambda r: b"home"); s.add("POST", "/bad", lambda r: 1 / 0); s.add("GET", "/go", lambda r: answer(302, b"", {"Location": "/"}))
ask = lambda m, p: s.handle(RequestReader().feed(f"{m} {p} HTTP/1.1\\r\\n\\r\\n".encode())[0])
assert ask("GET", "/user/7/posts").endswith(b"posts of 7") and ask("GET", "/").endswith(b"home") and b" 404 " in ask("GET", "/user/7") and b" 405 " in ask("POST", "/") and b" 302 " in ask("GET", "/go")
five = ask("POST", "/bad"); assert b" 500 " in five and b"zero" not in five.lower()
for bad in (b"hello\\r\\n\\r\\n", b"POST / HTTP/1.1\\r\\nContent-Length: x\\r\\n\\r\\n"):
    try:
        RequestReader().feed(bad)
    except ValueError:
        continue
    assert False, f"{bad!r} has to raise ValueError"
try:
    answer(200, b"", {"X": "a\\r\\nSet-Cookie: b"})
    assert False, "a line end in a header has to raise ValueError"
except ValueError:
    pass
''')

part("packets", "Packets of the internet", "ইন্টারনেটের প্যাকেট", "Network Stack", "", "socket scapy dpkt",
'''
def checksum(data: bytes) -> int
def make_ip(source: str, to: str, body: bytes, protocol: int = 6, ttl: int = 64) -> bytes
def read_ip(packet: bytes) -> dict
class Stream:
    Stream(first: int), .take(number: int, data: bytes) -> bytes, .wants -> int
checksum is that of the internet (RFC 1071): the 16-bit sums of ones' complement, turned round; an odd last byte is filled with 0. make_ip builds an IPv4 packet with a head of 20 bytes (version 4, length 5, no fragments, identification 0, flags 0). read_ip gives {"source", "to", "protocol", "ttl", "body"} and raises ValueError when it is too short, not version 4, its length does not fit or the checksum is wrong; bytes behind the total length are left out, options in the head are skipped.
Stream puts the data of a TCP connection in order again: first is the number of the first byte. take gives the bytes that can now be handed on in order (b"" while something is missing); pieces may come twice, overlap or come in any order; numbers go round after 2**32. wants is the number of the next missing byte.
''',
'''
import random, struct
assert checksum(bytes.fromhex("0001f203f4f5f6f7")) == 0x220D and checksum(b"") == 0xFFFF and checksum(b"\\x01") == 0xFEFF
head = bytes.fromhex("45000073000040004011b861c0a80001c0a800c7"); assert checksum(head) == 0
p = make_ip("192.168.0.1", "10.0.0.255", b"hi", 17, 9)
assert p[:20] == bytes.fromhex("45000016000000000911") + struct.pack("!H", checksum(bytes.fromhex("450000160000000009110000c0a800010a0000ff"))) + bytes.fromhex("c0a800010a0000ff") and p[20:] == b"hi"
assert read_ip(p + b"rest") == {"source": "192.168.0.1", "to": "10.0.0.255", "protocol": 17, "ttl": 9, "body": b"hi"}
for bad in (p[:15], p[:8] + b"\\x01" + p[9:], b"\\x65" + p[1:], p[:-1]):
    try:
        read_ip(bad)
    except ValueError:
        continue
    assert False, "a damaged packet has to raise ValueError"
r = random.Random(18)
for first in (0, 1000, 2**32 - 40):
    data = bytes(r.randrange(256) for _ in range(300)); s, out = Stream(first), b""
    cuts = [(a, min(300, a + r.randint(1, 40))) for a in range(0, 300, 9)] + [(a, a + 5) for a in range(0, 290, 31)]
    r.shuffle(cuts)
    for a, b in cuts: out += s.take((first + a) % 2**32, data[a:b])
    for a in range(0, 300, 20): out += s.take((first + a) % 2**32, data[a:a + 20])
    assert out == data and s.wants == (first + 300) % 2**32 and s.take(first, data[:9]) == b""
''')

part("ring", "Sharing work among machines", "অনেক মেশিনে কাজ ভাগ", "Distributed Systems", "sha1", "hashlib uhashring",
'''
class Ring:
    Ring(points=100), .add(machine), .remove(machine), .find(key, copies=1) -> list[str]
class Clock:
    Clock(me, times=None), .tick() -> dict, .send() -> dict, .receive(times: dict) -> dict, .times -> dict
def before(a: dict, b: dict) -> bool
Ring is consistent hashing: every machine stands at `points` places on a circle (by sha1 of f"{machine}#{i}"), a key belongs to the next machine on the circle; with copies it gives that many different machines, going on round the circle (fewer when there are not so many). When a machine comes or goes, only its share of the keys moves. An empty ring gives [].
Clock is a vector clock: tick counts one event of my own; send counts one and gives a copy of the times; receive takes for each machine the larger time and then counts one of my own. before(a, b): did everything in a happen before b (every time of a is <= that of b, a missing one is 0, and one is smaller)?
''',
'''
g = Ring(); assert g.find("x") == []
for m in "ABCD": g.add(m)
keys = [f"key{i}" for i in range(4000)]
was = {k: g.find(k)[0] for k in keys}
share = {m: sum(v == m for v in was.values()) for m in "ABCD"}
assert min(share.values()) > 500 and max(share.values()) < 1700, share
g.add("E"); now = {k: g.find(k)[0] for k in keys}
assert all(now[k] in (was[k], "E") for k in keys) and 350 < sum(now[k] == "E" for k in keys) < 1400
g.remove("E"); assert {k: g.find(k)[0] for k in keys} == was
three = g.find("key1", 3); assert len(set(three)) == 3 and three[0] == was["key1"] and len(g.find("key1", 9)) == 4
g.remove(was["key1"]); assert g.find("key1") == [three[1]]
a, b = Clock("a"), Clock("b"); a.tick(); m = a.send(); b.tick(); assert m == {"a": 2} and not before(m, b.times) and not before(b.times, m)
b.receive(m); assert b.times == {"a": 2, "b": 2} and before(m, b.times) and not before(b.times, m) and not before(m, dict(m)); a.tick(); assert m == {"a": 2}
''')
