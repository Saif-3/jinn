"""Networks that learn, words into numbers, seeing, sorting what is said."""

from . import part

part("autograd", "Numbers that know their slope", "নিজের ঢাল জানা সংখ্যা (autograd)", "Neural Network, AI Model", "", "torch tensorflow jax numpy autograd",
'''
class Value:
    Value(data: float), .data, .slope, + - * / ** (whole or broken number) unary -, also with plain numbers on either side, .exp(), .log(), .tanh(), .relu(), .back()
A number that remembers how it was calculated. back() sets .slope of the number itself to 1 and works out, from the end to the beginning, for every number that took part how fast the end changes with it (the chain rule); a number that is used several times gets the sum. Each call of back() begins anew: slopes of an earlier call are not added. A calculation of 5000 steps in a row works (no function that calls itself so deep).
''',
'''
import math, random
r = random.Random(31)
def f(a, b, c): return ((a * b + c).tanh() * (a - 2) / (b * b + 1) + (c.exp() + 3).log() * a ** 3 - (b * 2 - a).relu() + 1 / (a * a + 2) - -c)
for _ in range(60):
    x = [r.uniform(-1.5, 1.5) for _ in range(3)]
    v = [Value(p) for p in x]; out = f(*v); out.back()
    for i in range(3):
        up, down = [list(x) for _ in range(2)]; up[i] += 1e-5; down[i] -= 1e-5
        true = (f(*map(Value, up)).data - f(*map(Value, down)).data) / 2e-5
        assert abs(v[i].slope - true) < 1e-4, (i, v[i].slope, true)
    was = [p.slope for p in v]; out.back(); assert all(abs(a - p.slope) < 1e-12 for a, p in zip(was, v))
a = Value(3.0); b = a * a + a; b.back(); assert a.slope == 7 and b.slope == 1 and b.data == 12
long = a
for _ in range(5000): long = long + 1
long.back(); assert a.slope == 1 and long.data == 5003
''')

part("network", "Network that learns", "নিজে শেখা নেটওয়ার্ক", "Neural Network, AI Model, Visual Recognition System", "autograd", "torch tensorflow jax sklearn",
'''
class Network:
    Network(sizes: list[int], seed: int = 0), .answer(inputs: list[float]) -> list[float], .learn(rows: list[tuple[list[float], list[float]]], rounds: int, rate: float = 0.1) -> list[float], .numbers() -> list
Layers of neurons built out of the Value of the part before: Network([2, 8, 1]) has two inputs, a layer of 8 with tanh and one output without a bend. The weights at the beginning come from random.Random(seed), so the same seed gives the same network. learn goes over all rows `rounds` times, each time taking the mean of the squared differences, its slopes, and one step of every weight and bias against its slope; it gives the list of these means, one for each round. numbers gives all weights and biases.
''',
'''
xor = [([0.0, 0.0], [0.0]), ([0.0, 1.0], [1.0]), ([1.0, 0.0], [1.0]), ([1.0, 1.0], [0.0])]
good = 0
for seed in range(4):
    n = Network([2, 8, 1], seed); mean = n.learn(xor, 500, 0.15)
    assert len(mean) == 500 and mean[-1] < mean[0]; good += all(abs(n.answer(x)[0] - y[0]) < 0.35 for x, y in xor)
assert good >= 3, f"only {good} of 4 learned xor"
n = Network([3, 5, 2], 1); assert len(n.numbers()) == 3 * 5 + 5 + 5 * 2 + 2 and len(n.answer([0.1, 0.2, 0.3])) == 2 and n.answer([1, 2, 3]) == Network([3, 5, 2], 1).answer([1, 2, 3]) != Network([3, 5, 2], 2).answer([1, 2, 3])
line = Network([1, 1], 3); line.learn([([x / 4], [2 * x / 4 - 1]) for x in range(-4, 5)], 300, 0.1); assert abs(line.answer([0.6])[0] - 0.2) < 0.05
''')

part("word_pieces", "Words into numbers (BPE)", "শব্দকে সংখ্যা করা (টোকেন)", "AI Model", "", "tiktoken tokenizers sentencepiece",
'''
class Pieces:
    Pieces(text: str, count: int), .encode(text: str) -> list[int], .decode(numbers: list[int]) -> str, .words -> dict[int, bytes]
How language models cut text: byte pair encoding. The numbers 0…255 are the bytes of UTF-8; then, until there are `count` pieces, the pair of neighbours that stands most often in the text (at an equal number the smaller pair of numbers) becomes a new piece and is joined everywhere, from left to right; it ends when no pair stands twice. encode joins in the order in which the pieces were learned. decode(encode(x)) == x for every text, also with letters that were not in the lesson; broken bytes become \\ufffd.
''',
'''
p = Pieces("aaabdaaabac", 259)
assert p.words[256] == b"aa" and p.words[257] in (b"aaa", b"ab") and len(p.words) == 259 and p.decode(p.encode("aaabdaaabac")) == "aaabdaaabac" and len(p.encode("aaabdaaabac")) == 5
text = "বাংলা ভাষা বাংলা গান, the cat and the hat and the bat. " * 12
q = Pieces(text, 330)
assert len(q.encode(text)) < len(text.encode()) / 4 and q.decode(q.encode(text)) == text
for t in ("", "x", "নতুন শব্দ 😀 the", "\\n\\n  "): assert q.decode(q.encode(t)) == t
assert q.encode("the") == q.encode("the") and all(0 <= n < 330 for n in q.encode(text)) and q.decode([255, 65]) == "\\ufffdA"
assert len(Pieces("abc", 400).words) == 256 and Pieces("abab", 400).words[256] == b"ab"
''')

part("attention", "Attention", "মনোযোগ (ট্রান্সফরমারের হৃদয়)", "AI Model", "", "torch tensorflow jax numpy",
'''
def softmax(xs: list[float]) -> list[float]
def attention(queries, keys, values, blind_ahead: bool = False) -> tuple[list[list[float]], list[list[float]]]
def heads(rows, wq, wk, wv, wo, count: int, blind_ahead: bool = True) -> list[list[float]]
def sample(scores: list[float], heat: float, top: int, rng) -> int
Everything is a list of rows of numbers. softmax also works for numbers such as 1000 and -1000. attention gives (rows, weights): weights = softmax of query·key / sqrt(length of a key), for each query over all keys, and a row is the sum of the values by these weights; with blind_ahead the query i sees only the keys 0…i, the others have the weight 0.
heads: rows times the matrices wq, wk, wv (row times matrix), each result cut into `count` equal parts along its length, attention in each part alone, the parts put together again and multiplied by wo.
sample chooses the number of a score as language models do: heat 0 takes the largest (the first of equals); else scores/heat, only the `top` largest, softmax, and rng.random() chooses.
''',
'''
import math, random
r = random.Random(33); near = lambda a, b: abs(a - b) < 1e-9
s = softmax([1000.0, 1001.0, -1000.0]); assert near(sum(s), 1) and near(s[1] / s[0], math.e) and s[2] < 1e-300 and all(near(p, 1 / 3) for p in softmax([5, 5, 5]))
Q, K, V = ([[r.uniform(-2, 2) for _ in range(w)] for _ in range(n)] for n, w in ((3, 4), (3, 4), (3, 2)))
for blind in (False, True):
    out, w = attention(Q, K, V, blind)
    for i in range(3):
        e = [math.exp(sum(a * b for a, b in zip(Q[i], K[j])) / 2) if not blind or j <= i else 0 for j in range(3)]
        assert all(near(w[i][j], e[j] / sum(e)) for j in range(3)) and all(near(out[i][c], sum(e[j] / sum(e) * V[j][c] for j in range(3))) for c in range(2))
one = [[float(i == j) for j in range(4)] for i in range(4)]; rows = [[r.uniform(-1, 1) for _ in range(4)] for _ in range(5)]
two = heads(rows, one, one, one, one, 2); left, _ = attention([x[:2] for x in rows], [x[:2] for x in rows], [x[:2] for x in rows], True); right, _ = attention([x[2:] for x in rows], [x[2:] for x in rows], [x[2:] for x in rows], True)
assert all(near(a, b) for x, y, z in zip(two, left, right) for a, b in zip(x, y + z)) and all(near(a, b) for a, b in zip(two[0], rows[0]))
changed = heads(rows[:4] + [[9.0] * 4], one, one, one, one, 2); assert all(near(a, b) for x, y in zip(changed[:4], two[:4]) for a, b in zip(x, y)), "a later word must not change an earlier one"
assert sample([1, 5, 5, 2], 0, 3, r) == 1; got = [sample([0.0, 1.0, 2.0, -1.0], 1.0, 2, r) for _ in range(4000)]
assert set(got) == {1, 2} and abs(got.count(2) / 4000 - math.e / (1 + math.e)) < 0.04
''')

part("seeing", "Seeing shapes in a picture", "ছবিতে জিনিস চেনা", "Visual Recognition System, Augmented Reality", "", "cv2 numpy PIL scipy skimage sklearn",
'''
def blur(picture, times: int = 1) -> list[list[float]]
def edges(picture) -> list[list[float]]
def shapes(picture, over: float) -> list[dict]
def nearest(known: list[tuple[list[float], str]], one: list[float], count: int = 3) -> str
A picture is a list of rows of numbers from 0 to 1. blur: each pixel becomes the mean of itself and its up to 8 neighbours (at the edge only those that exist). edges: the strength of the change by Sobel, sqrt(gx² + gy²), where a neighbour outside of the picture has the value of the nearest pixel in it.
shapes: pixels that are larger than `over` and touch each other on a side or a corner are one shape: {"size": number of pixels, "box": (left, top, right, bottom) with the last ones included, "middle": (x, y) the mean, "holes": how many areas of other pixels it encloses completely (these are connected only over sides)}; the largest first, equal ones by top, then left. It has to work for a shape of 40,000 pixels.
nearest: the name that most of the `count` nearest known ones have (distance by the squares); at a tie the one of them that is nearest.
''',
'''
rows = lambda *s: [[float(c == "#") for c in row] for row in s]
p = rows("##..#", "#...#", "...#.", "###..", "#.#..", "###..")
s = shapes(p, 0.5); assert [(a["size"], a["holes"]) for a in s] == [(11, 1), (3, 0)], s
assert s[0]["box"] == (0, 0, 4, 5) and s[1]["middle"] == (1 / 3, 1 / 3) and shapes(p, 2) == []
eight = rows("###", "#.#", "###", "#.#", "###"); assert shapes(eight, 0.5)[0]["holes"] == 2 and shapes(rows("#.#", "#.#"), 0.5)[0]["holes"] == 0 and shapes(rows(".#.", "#.#", ".#."), 0.5)[0]["holes"] == 1
assert shapes([[1.0] * 200 for _ in range(200)], 0.5)[0]["size"] == 40000
b = blur([[0, 0, 0], [0, 9, 0], [0, 0, 0]]); assert b[1][1] == 1 and b[0][0] == 9 / 4 and b[0][1] == 9 / 6
e = edges([[0, 0, 1, 1]] * 4); assert e[1] == [0, 4, 4, 0] and e[0] == [0, 4, 4, 0] and edges([[0.5] * 3] * 3) == [[0, 0, 0]] * 3
known = [([0, 0], "a"), ([0, 1], "a"), ([5, 5], "b"), ([5, 6], "b"), ([6, 5], "b")]; assert nearest(known, [1, 1]) == "a" and nearest(known, [4, 4]) == "b" and nearest([([0], "x"), ([3], "y")], [1], 2) == "x"
''')

part("bot_brain", "Bot that sorts what is said", "কথা বুঝে সাজানো বট", "Bot, AI Model", "", "sklearn nltk spacy",
'''
class Sorter:
    .learn(text: str, kind: str), .guess(text: str) -> tuple[str, float] | None, .forget(text: str, kind: str)
class Bot:
    Bot(sorter), .on(kind, function), .hear(who: str, text: str) -> str
Sorter is naive Bayes over words (runs of characters whose unicodedata.category begins with L, M or N, in small letters), with 1 added to each count (over all words known), and the logarithm of how often a kind was learned as the start; guess gives (kind, how sure from 0 to 1, worked out from the scores of all kinds by softmax), None while nothing was learned; words that were never learned are left out; equal ones by name. forget takes one lesson back exactly.
Bot calls the function of the guessed kind as function(memory, text), where memory is a dict that belongs to this person alone and stays from sentence to sentence, and gives back its answer. If the sorter is less than 0.6 sure, or there is no function for it, it gives "?". A function may give back (question, next): then the next sentence of this person goes to next(memory, text) and not to the sorter.
''',
'''
import math
s = Sorter(); assert s.guess("hi") is None
for t, k in (("কী আবহাওয়া আজ", "weather"), ("will it rain today", "weather"), ("আবহাওয়া কেমন", "weather"), ("play a song", "music"), ("গান চালাও", "music")): s.learn(t, k)
V = len(set("কী আবহাওয়া আজ will it rain today কেমন play a song গান চালাও".split()))
a, b = math.log(3 / 5) + math.log(3 / (9 + V)), math.log(2 / 5) + math.log(1 / (5 + V))
kind, sure = s.guess("আবহাওয়া??"); assert kind == "weather" and abs(sure - 1 / (1 + math.exp(b - a))) < 1e-9
assert s.guess("PLAY গান")[0] == "music" and s.guess("zzz")[0] == "weather" and abs(s.guess("zzz")[1] - 0.6) < 1e-9
before = s.guess("rain song"); s.learn("rain rain", "music"); assert s.guess("rain song") != before; s.forget("rain rain", "music"); assert s.guess("rain song") == before
b = Bot(s); b.on("music", lambda m, t: m.setdefault("n", []).append(t) or f"{len(m['n'])} songs")
b.on("weather", lambda m, t: ("where?", lambda m, t: f"sun in {t}"))
assert b.hear("saif", "play গান") == "1 songs" and b.hear("saif", "গান চালাও") == "2 songs" and b.hear("rahim", "play a song") == "1 songs"
assert b.hear("saif", "আবহাওয়া কেমন আজ") == "where?" and b.hear("rahim", "গান চালাও") == "2 songs" and b.hear("saif", "Dhaka") == "sun in Dhaka" and b.hear("saif", "song play") == "3 songs"
assert Bot(s).hear("x", "play a song") == "?"
''')
