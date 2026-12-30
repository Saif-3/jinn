"""Processors, memory, operating systems, pictures in space, games."""

from . import part

part("adder", "Arithmetic out of one gate", "একটা গেট থেকে যোগ-বিয়োগ", "Processor", "", "operator",
'''
def nand(a: int, b: int) -> int
def alu(a: list[int], b: list[int], op: str) -> dict
Bits are 0 or 1, the lowest first. nand is the only function that may calculate with bits; everything else (not, and, or, xor, full adder, selection) is put together out of nand, without + - * & | ^ ~ or the words and, or, not on bits.
alu works on two lists of the same length: op "add", "sub" (two's complement), "and", "or", "xor", "less" (is a smaller than b as numbers without sign; the answer stands in the lowest bit). Gives {"out": bits, "carry": 0 or 1 (of add: does it run over; of sub: 1 when a >= b), "zero": 1 when all of out are 0, "negative": the highest bit of out}; carry is 0 for the other ops.
''',
'''
import random
r = random.Random(21)
bits = lambda n, w: [n >> i & 1 for i in range(w)]
num = lambda b: sum(x << i for i, x in enumerate(b))
assert [nand(a, b) for a in (0, 1) for b in (0, 1)] == [1, 1, 1, 0]
for w in (1, 4, 8, 16):
    for _ in range(120):
        a, b = r.randrange(1 << w), r.randrange(1 << w)
        for op, true, carry in (("add", a + b, a + b >> w), ("sub", a - b, int(a >= b)), ("and", a & b, 0), ("or", a | b, 0), ("xor", a ^ b, 0), ("less", int(a < b), 0)):
            got = alu(bits(a, w), bits(b, w), op); want = true % (1 << w)
            assert got == {"out": bits(want, w), "carry": carry, "zero": int(want == 0), "negative": want >> w - 1 & 1}, (op, a, b, w, got)
''')

part("cpu", "Computer with an assembler", "ছোট কম্পিউটার আর অ্যাসেম্বলার", "Processor, Emulator / Virtual Machine", "", "",
'''
def assemble(text: str) -> bytes
class Machine:
    Machine(code: bytes), .run(most=100000) -> list[int], .r -> list[int], .memory -> bytearray
A computer with 256 bytes of memory (the code lies from 0 on), four registers r0…r3 with 8 bits, a stack that grows down from 255, a flag Z and a flag C. Each instruction is one byte for the operation and then one byte for each operand (register number, number, address).
Operations and their bytes: halt 0; set r,n 1; copy r,s 2; load r,[a] 3; store r,[a] 4; load r,[s] 5; store r,[s] 6; add r,s 7; sub r,s 8; mul r,s 9; and r,s 10; or r,s 11; xor r,s 12; cmp r,s 13; jump a 14; jz a 15; jnz a 16; jc a 17; push r 18; pop r 19; call a 20; ret 21; out r 22; addi r,n 23. In 4 and 6 the register that is stored is the first operand.
Results are cut to 8 bits. add, addi, sub, mul, and, or, xor, cmp set Z when the result is 0, and C when it ran over (add, addi, mul) or when r < s (sub, cmp), else to 0; cmp changes no register. call pushes the address of the next instruction.
The assembler: one instruction in a line, ; begins a comment, "name:" marks an address (also before an instruction in the same line), names of marks may stand wherever a number may, also before they are defined, and in [ ]; numbers as 12, 0x1F or 'A'; "data 1, 2, 'x'" puts bytes there. A mistake raises ValueError with the number of the line (from 1).
run gives back the list of what out gave; an unknown operation raises ValueError, and after `most` instructions it raises RuntimeError.
''',
'''
assert assemble("set r1, 5\\nout r1 ; five\\nhalt") == bytes([1, 1, 5, 22, 1, 0]) and assemble("jump end\\nend: halt") == bytes([14, 2, 0]) and assemble("store r2,[x]\\nx: data 1,'A',0x1f") == bytes([4, 2, 3, 1, 65, 31])
assert Machine(assemble("set r0, 0\\nset r1, 1\\nset r2, 10\\nset r3, 1\\nagain: add r0, r2\\nsub r2, r3\\njnz again\\nout r0\\nhalt")).run() == [55]
fact = """
    set r0, 5
    call fact
    out r1
    halt
fact:                 ; r1 = r0!
    set r2, 0
    cmp r0, r2
    jnz more
    set r1, 1
    ret
more: push r0
    addi r0, 255
    call fact
    pop r0
    mul r1, r0
    ret
"""
assert Machine(assemble(fact)).run() == [120]
say = "set r0, text\\nset r2, 0\\nnext: load r1, [r0]\\ncmp r1, r2\\njz done\\nout r1\\naddi r0, 1\\njump next\\ndone: halt\\ntext: data 'H', 'i', 0"
assert bytes(Machine(assemble(say)).run()) == b"Hi"
m = Machine(assemble("set r0, 200\\nset r1, 100\\nadd r0, r1\\njc yes\\nout r1\\nyes: out r0\\nset r2, 0x80\\nstore r0, [r2]\\nload r3, [0x80]\\nout r3\\ncmp r1, r0\\njc no\\nout r1\\nno: halt"))
assert m.run() == [44, 44, 100] and m.r[3] == 44 and m.memory[128] == 44
try:
    Machine(assemble("a: jump a")).run(500)
    assert False, "an endless loop has to raise RuntimeError"
except RuntimeError:
    pass
for bad, line in (("halt\\nfly r1", "2"), ("set r9, 1", "1"), ("jump nowhere", "1"), ("set r1, 300", "1")):
    try:
        assemble(bad)
    except ValueError as exc:
        assert line in str(exc), exc
        continue
    assert False, f"{bad!r} has to raise ValueError"
''')

part("allocator", "Memory allocator", "মেমোরি ভাগ করে দেওয়া", "Memory Allocator, Operating System", "", "",
'''
class Memory:
    Memory(size: int), .take(count: int) -> int | None, .give(at: int), .grow(at: int, count: int) -> int | None, .data -> bytearray, .free() -> int, .check()
Hands out pieces of ONE bytearray (`data`, `size` bytes), and keeps its own notes (length of each piece, is it taken) inside this same bytearray, in heads of 8 bytes before the pieces, with nothing else to remember them in. take gives the place of the first usable byte, always a multiple of 8, or None when there is no room; count 0 or less raises ValueError. give frees a piece and joins it with free neighbours on both sides; a place that was not given out, or twice, raises ValueError. grow changes the length of a piece, in its place when it can, else elsewhere with its bytes copied; None when there is no room, and then the old one stays. free: how many bytes can be taken in ONE piece now at most. check raises AssertionError when the notes contradict each other.
''',
'''
import random
r = random.Random(22)
m, have = Memory(8192), {}
most = m.free(); assert most >= 8192 - 32
for step in range(4000):
    if r.random() < 0.55:
        n = r.randint(1, 300); at = m.take(n)
        if at is None:
            assert m.free() < n + 16
        else:
            fill = bytes([step % 251]) * n
            assert at % 8 == 0 and all(at + n <= a or a + len(f) <= at for a, f in have.items()), "two pieces lie over each other"
            m.data[at:at + n] = fill; have[at] = fill
    elif have:
        at = r.choice(list(have))
        if r.random() < 0.3:
            n = r.randint(1, 400); new = m.grow(at, n); old = have[at]
            if new is not None:
                del have[at]; assert bytes(m.data[new:new + min(n, len(old))]) == old[:n]
                fill = bytes([step % 249]) * n; m.data[new:new + n] = fill; have[new] = fill
        else:
            m.give(at); del have[at]
    if step % 100 == 0:
        m.check(); assert all(bytes(m.data[a:a + len(f)]) == f for a, f in have.items()), "somebody wrote into a piece of somebody else"
spare = next(iter(have)); m.give(spare); del have[spare]
for bad in (spare, 5, 8192):
    try:
        m.give(bad)
    except ValueError:
        continue
    assert False, f"give({bad}) has to raise ValueError"
for a in list(have): m.give(a)
m.check(); assert m.free() == most and m.take(most) is not None and m.take(1) is None
''')

part("scheduler", "Kernel that shares out time", "সময় ভাগ করা কার্নেল", "Operating System, Docker", "heap", "asyncio threading sched queue",
'''
class Kernel:
    .start(program, *args, priority=0) -> int, .run() -> list
Programs are generator functions. They ask the kernel with yield: ("sleep", ticks), ("log", value), ("start", program, args) → gives the number of the new process, ("wait", number) → gives what it returned (at once if it has ended), ("send", number, value) → True or False when that process does not exist or has ended, ("receive",) → the next message, waits for it, ("exit", value), and None (only lets others go on).
Processes are numbered from 1. run works until nobody can go on, and gives the list of all logged values. One step of one process at a time: the ready process with the highest priority, among equals the one that has been ready longest; every step takes one tick; when all sleep the time jumps ahead. A process that sleeps n ticks is ready again when at least n ticks have passed since its yield. A started process has the priority of the one that started it.
A program that raises ends only itself: ("error", number, text of the exception) is logged. When at the end somebody still waits for something that never comes, ("stuck", number) is logged for each, in order.
''',
'''
def say(word, n):
    for i in range(n):
        yield ("log", f"{word}{i}")
k = Kernel(); assert k.start(say, "a", 3) == 1 and k.start(say, "b", 2) == 2 and k.run() == ["a0", "b0", "a1", "b1", "a2"]
k = Kernel(); k.start(say, "low", 2); k.start(say, "high", 2, priority=5); assert k.run() == ["high0", "high1", "low0", "low1"]
def child(x):
    yield ("sleep", 5)
    return x * 2
def parent():
    n = yield ("start", child, (21,))
    v = yield ("wait", n)
    yield ("log", (n, v))
    yield ("log", (yield ("wait", n)))
    yield ("log", (yield ("send", n, "x")))
k = Kernel(); k.start(parent); assert k.run() == [(2, 42), 42, False]
def slow(n):
    yield ("sleep", n)
    yield ("log", n)
k = Kernel(); [k.start(slow, n) for n in (30, 10, 20)]; assert k.run() == [10, 20, 30]
def server():
    while True:
        m = yield ("receive",)
        if m == "stop":
            yield ("exit", "bye")
        yield ("log", m)
def client(to):
    for m in ("one", "two", "stop"):
        yield ("send", to, m)
    yield ("log", (yield ("wait", to)))
k = Kernel(); s = k.start(server); k.start(client, s); assert k.run() == ["one", "two", "bye"]
def bad():
    yield None
    raise RuntimeError("oh")
def alone():
    yield ("receive",)
k = Kernel(); k.start(bad); k.start(alone); k.start(say, "z", 1); out = k.run(); assert sorted(map(str, out)) == sorted(map(str, ["z0", ("error", 1, "oh"), ("stuck", 2)])) and out[-1] == ("stuck", 2)
''')

part("layers", "Layers of a container", "কনটেইনারের স্তর", "Docker", "sha1", "docker tarfile",
'''
class Layers:
    .layer(files: dict[str, bytes | None], below: str | None = None) -> str, .view(top: str) -> dict[str, bytes], .open(top: str) -> Container, .stored() -> int
class Container:
    .read(path) -> bytes, .write(path, data), .remove(path), .list(folder="/") -> list[str], .commit() -> str
Files of an image in layers that never change, as containers use them. A layer holds what is new, and None for what was taken away; taking away a folder "/a" takes away everything below it, and a layer may at the same time put new files into it. Its name is the sha256 of its content and the name of the layer below, so the same layer has the same name and is kept once; the same content of a file is kept once over all layers (stored: number of bytes kept as contents of files).
A Container sees all layers as one and writes only into a thin layer of its own on top (copy on write); others who opened the same image see nothing of it. read and remove of what is not there raise KeyError. Paths begin with "/" and mean the same with double or closing slashes and with "." and ".." in them; ".." never leads out of "/". list gives the names directly in a folder, in order, folders with "/" at the end. commit makes its changes a new layer and gives its name (the old one when nothing was changed).
''',
'''
l = Layers()
base = l.layer({"/bin/sh": b"shell", "/etc/a.conf": b"1", "/etc/b.conf": b"2"}); app = l.layer({"/app/run": b"go", "/etc/a.conf": b"9", "/copy": b"shell"}, base)
assert l.layer({"/bin/sh": b"shell", "/etc/a.conf": b"1", "/etc/b.conf": b"2"}) == base and l.layer({"/bin/sh": b"other"}) != base and l.layer({"/x": b"1"}, base) != l.layer({"/x": b"1"}, app)
assert l.view(app) == {"/bin/sh": b"shell", "/etc/a.conf": b"9", "/etc/b.conf": b"2", "/app/run": b"go", "/copy": b"shell"} and l.view(base)["/etc/a.conf"] == b"1"
assert l.stored() == len(b"shell" + b"1" + b"2" + b"go" + b"9" + b"other")
gone = l.layer({"/etc": None, "/etc/new": b"n"}, app); assert sorted(l.view(gone)) == ["/app/run", "/bin/sh", "/copy", "/etc/new"]
c, d = l.open(app), l.open(app)
assert c.list() == ["app/", "bin/", "copy", "etc/"] and c.list("/etc/") == ["a.conf", "b.conf"] and c.read("//etc/../etc/./a.conf") == b"9" and c.read("/../../copy") == b"shell"
c.write("/etc/a.conf", b"mine"); c.remove("/bin/sh"); c.write("/tmp/x/y", b"z")
assert c.read("/etc/a.conf") == b"mine" and d.read("/etc/a.conf") == b"9" and d.read("/bin/sh") == b"shell" and c.list("/tmp") == ["x/"] and "bin/" not in c.list()
for f in (lambda: c.read("/bin/sh"), lambda: c.remove("/bin/sh"), lambda: d.read("/tmp/x/y")):
    try:
        f()
    except KeyError:
        continue
    assert False, "what is not there has to raise KeyError"
new = c.commit(); assert "/bin/sh" not in l.view(new) and l.view(new)["/tmp/x/y"] == b"z" and l.view(app)["/bin/sh"] == b"shell" and d.commit() == app
''')

part("matrix", "Systems of equations", "সমীকরণ সমাধান (ম্যাট্রিক্স)", "3D Renderer, Augmented Reality, Neural Network", "", "numpy scipy fractions",
'''
def multiply(a: list[list[float]], b: list[list[float]]) -> list[list[float]]
def solve(a: list[list[float]], b: list[float]) -> list[float]
def inverse(a: list[list[float]]) -> list[list[float]]
def homography(four: list[tuple[float, float]], to: list[tuple[float, float]]) -> list[list[float]]
def carry(h: list[list[float]], point: tuple[float, float]) -> tuple[float, float]
solve and inverse choose the largest number of the column each time (Gauss with pivoting) and raise ValueError when there is no single solution (also when it is only a rounding error away from that). homography: the 3×3 matrix with 1 in the last corner that carries four points of one plane to four of another, as augmented reality needs it to lay a picture on a wall; carry applies it to a point.
''',
'''
import random
r = random.Random(23)
near = lambda a, b, e=1e-6: abs(a - b) < e * max(1, abs(b))
for n in (1, 2, 3, 5, 8):
    for _ in range(25):
        a = [[r.uniform(-9, 9) for _ in range(n)] for _ in range(n)]; x = [r.uniform(-9, 9) for _ in range(n)]
        b = [sum(p * q for p, q in zip(row, x)) for row in a]
        assert all(near(p, q, 1e-4) for p, q in zip(solve(a, b), x))
        one = multiply(a, inverse(a)); assert all(near(one[i][j], float(i == j), 1e-4) for i in range(n) for j in range(n))
assert solve([[0, 2], [3, 0]], [4, 9]) == [3, 2] and multiply([[1, 2, 3]], [[1], [0], [2]]) == [[7]]
for bad in ([[1, 2], [2, 4]], [[0.1, 0.2], [0.3, 0.6]], [[0, 0], [0, 0]]):
    try:
        solve(bad, [1, 2])
    except ValueError:
        continue
    assert False, f"{bad} has no single solution"
a, b = [(0, 0), (1, 0), (1, 1), (0, 1)], [(10, 12), (50, 20), (45, 60), (8, 40)]
h = homography(a, b); assert h[2][2] == 1 and all(near(p, q) for s, t in zip(a, b) for p, q in zip(carry(h, s), t))
k = homography(b, a); assert all(near(p, q) for p, q in zip(carry(k, carry(h, (0.3, 0.7))), (0.3, 0.7)))
''')

part("ray", "Rays of light", "আলোর রশ্মি দিয়ে ছবি", "3D Renderer", "", "numpy trimesh pyrender",
'''
def hit_sphere(origin, direction, centre, radius) -> float | None
def hit_triangle(origin, direction, a, b, c) -> float | None
def picture(spheres: list[dict], light, width: int, height: int) -> list[list[float]]
Points and directions are tuples of three numbers; a direction may have any length. hit gives the distance along the ray, in lengths of the direction, to the first place in front of the origin (more than 0.000001), else None; from inside a sphere it is the place where it leaves. A triangle counts from both sides, its edge belongs to it.
picture: the eye stands at (0, 0, 0) and looks along -z; the picture plane lies at z = -1, reaches from -1 to 1 in x and, with square pixels, height/width as far in y; each pixel (rows from the top) is asked at its middle. Spheres are {"centre", "radius", "colour" between 0 and 1}. A pixel is colour * (0.1 + 0.9 * max(0, n·l)), with n the outer normal and l the direction to the light, both of length 1; 0.1 * colour when another sphere stands between it and the light; 0 where nothing is.
''',
'''
near = lambda a, b: a is not None and abs(a - b) < 1e-6
assert near(hit_sphere((0, 0, 0), (0, 0, -1), (0, 0, -5), 1), 4) and near(hit_sphere((0, 0, 0), (0, 0, -2), (0, 0, -5), 1), 2) and near(hit_sphere((0, 0, -5), (1, 0, 0), (0, 0, -5), 1.5), 1.5)
assert hit_sphere((0, 0, 0), (0, 0, 1), (0, 0, -5), 1) is None and hit_sphere((0, 2, 0), (0, 0, -1), (0, 0, -5), 1) is None
A, B, C = (0, 0, -2), (2, 0, -2), (0, 2, -2)
assert near(hit_triangle((0.5, 0.5, 0), (0, 0, -1), A, B, C), 2) and near(hit_triangle((0.5, 0.5, 0), (0, 0, -1), A, C, B), 2) and near(hit_triangle((1, 1, 0), (0, 0, -4), A, B, C), 0.5)
assert hit_triangle((1.5, 1.5, 0), (0, 0, -1), A, B, C) is None and hit_triangle((0.5, 0.5, -3), (0, 0, -1), A, B, C) is None and hit_triangle((0, 0, 0), (1, 0, 0), A, B, C) is None
p = picture([{"centre": (0, 0, -3), "radius": 1, "colour": 1.0}], (0, 0, 0), 21, 21)
assert len(p) == 21 and len(p[0]) == 21 and near(p[10][10], 1.0) and p[0][0] == 0 and all(near(p[y][x], p[y][20 - x]) for y in range(21) for x in range(21)) and 0.1 < p[10][7] < p[10][8] < 1
up = picture([{"centre": (0, 0, -3), "radius": 1, "colour": 0.5}], (0, 50, -3), 21, 21); assert up[8][10] > up[12][10] and near(up[13][10], 0.05)
dark = picture([{"centre": (0, 0, -3), "radius": 0.5, "colour": 1}, {"centre": (0, 2, -3), "radius": 0.5, "colour": 1}], (0, 50, -3), 41, 41); assert max(max(r) for r in dark[15:27]) < 0.11
wide = picture([], (0, 0, 0), 8, 4); assert len(wide) == 4 and len(wide[0]) == 8
''')

part("physics", "Bodies that push each other", "ধাক্কা খাওয়া বস্তু (ফিজিক্স)", "Physics Engine, Game", "", "pymunk Box2D numpy",
'''
class World:
    World(gravity=(0.0, 0.0), walls=None), .add(x, y, radius, mass=1.0, vx=0.0, vy=0.0, bounce=1.0) -> dict, .step(dt), .bodies -> list[dict]
Round bodies in a plane; a body is a dict with x, y, vx, vy, radius, mass, bounce, and step changes these. walls is (left, top, right, bottom), y grows downwards. step: first the speed changes by gravity, then the place by the speed; then bodies that touch and move towards each other push each other along the line between their middles, so that momentum is kept and the speed along this line is turned round times the smaller of both bounces; walls turn the speed round times the bounce of the body. Bodies that lie over each other are moved apart, each by the share of the other's mass, and never stand outside of the walls. mass 0 means that a body cannot be moved. With bounce 1 and without gravity the energy stays the same.
''',
'''
import math, random
near = lambda a, b, e=1e-6: abs(a - b) < e
w = World(); a = w.add(0, 0, 1, 1, vx=2); b = w.add(5, 0, 1, 1)
for _ in range(400): w.step(0.01)
assert near(a["vx"], 0) and near(b["vx"], 2) and near(a["vy"], 0)
w = World(); a = w.add(0, 0, 1, 2, vx=3); b = w.add(4, 0, 1, 1, bounce=0)
for _ in range(300): w.step(0.01)
assert near(a["vx"], 2) and near(b["vx"], 2)
w = World(); wall = w.add(0, 0, 1, 0); b = w.add(5, 0, 1, 3, vx=-1)
for _ in range(600): w.step(0.01)
assert (wall["x"], wall["vx"]) == (0, 0) and near(b["vx"], 1)
r = random.Random(24); w = World(walls=(0, 0, 40, 40))
for i in range(12): w.add(4 + 9 * (i % 4), 5 + 12 * (i // 4), 1.5, r.uniform(1, 4), r.uniform(-5, 5), r.uniform(-5, 5))
energy = lambda: sum(b["mass"] * (b["vx"] ** 2 + b["vy"] ** 2) / 2 for b in w.bodies)
e = energy(); turned = 0
for _ in range(4000):
    was = [b["vx"] for b in w.bodies]; w.step(0.005); turned += sum(p != b["vx"] for p, b in zip(was, w.bodies))
    assert all(1.4 < b["x"] < 38.6 and 1.4 < b["y"] < 38.6 for b in w.bodies)
assert turned > 40 and near(energy() / e, 1, 1e-6), (energy(), e)
assert all(math.dist((p["x"], p["y"]), (q["x"], q["y"])) > 2.8 for i, p in enumerate(w.bodies) for q in w.bodies[:i])
w = World((0, 10), (0, 0, 10, 10)); b = w.add(5, 2, 1, bounce=0.5)
for _ in range(5000): w.step(0.004)
assert abs(b["y"] - 9) < 0.05 and abs(b["vy"]) < 0.3
''')

part("voxels", "World of cubes", "ঘনকের জগৎ (ভক্সেল)", "Voxel Engine, Game", "", "numpy noise",
'''
def noise(x: float, y: float, seed: int = 0) -> float
def land(size: int, height: int, seed: int = 0) -> dict[tuple[int, int, int], str]
def faces(cubes: dict) -> list[tuple]
def merged(cubes: dict) -> list[tuple]
def aim(cubes: dict, eye, direction, far: float) -> tuple | None
noise is smooth and the same every time: between 0 and 1, without jumps (a step of 0.01 changes it by less than 0.05), different for other seeds. land fills columns (x, y up, z) for 0 <= x, z < size from y = 0 to a height below `height` that comes from noise; the top is "grass", up to two below it "earth", the rest "stone".
faces: (x, y, z, side, kind) with side in "+x -x +y -y +z -z" for each side of a cube on which no other cube lies: only those have to be drawn. merged joins neighbouring faces of the same side and kind into rectangles: (side, layer, a, b, wide, high, kind); layer is the coordinate along the axis of the side, a and b the smallest of the two others in the order x, y, z without that axis, wide goes along a and high along b. Together they cover exactly the same faces, none twice, and a flat floor of one kind is ONE rectangle.
aim follows the eye through the cubes one after the other (each cube fills x to x+1 …) and gives (cube, side that is hit) of the first one within `far`, else None.
''',
'''
import math, random
vals = [noise(i * 0.01, 3.3) for i in range(800)]
assert all(0 <= v <= 1 for v in vals) and max(vals) - min(vals) > 0.2 and max(abs(a - b) for a, b in zip(vals, vals[1:])) < 0.05 and noise(1.7, 2.2, 5) == noise(1.7, 2.2, 5) and any(noise(i + 0.5, 0.5, 1) != noise(i + 0.5, 0.5, 2) for i in range(5))
w = land(12, 9, 4); tops = {}
for x, y, z in w: tops[x, z] = max(tops.get((x, z), 0), y)
assert len(tops) == 144 and max(tops.values()) < 9 and all((x, y, z) in w for (x, z), t in tops.items() for y in range(t + 1)) and all(w[x, t, z] == "grass" and (t < 1 or w[x, t - 1, z] == "earth") and (t < 3 or w[x, t - 3, z] == "stone") for (x, z), t in tops.items())
r = random.Random(25); D = {"+x": (1, 0, 0), "-x": (-1, 0, 0), "+y": (0, 1, 0), "-y": (0, -1, 0), "+z": (0, 0, 1), "-z": (0, 0, -1)}
for cubes in (w, {(r.randint(0, 4), r.randint(0, 4), r.randint(0, 4)): r.choice("ab") for _ in range(60)}, {}):
    want = {(x, y, z, s, k) for (x, y, z), k in cubes.items() for s, (a, b, c) in D.items() if (x + a, y + b, z + c) not in cubes}
    got = faces(cubes); assert len(got) == len(want) and set(got) == want
    over = []
    for s, layer, a, b, wide, high, k in merged(cubes):
        axis = "xyz".index(s[1])
        for i in range(wide):
            for j in range(high):
                p = [a + i, b + j]; p.insert(axis, layer); over.append((*p, s, k))
    assert len(over) == len(want) and set(over) == want
floor = {(x, 0, z): "a" for x in range(6) for z in range(4)}; assert len(merged(floor)) == 6 and ("+y", 0, 0, 0, 6, 4, "a") in merged(floor)
assert aim({(0, 0, -5): "a", (0, 0, -8): "b"}, (0.5, 0.5, 0.5), (0, 0, -1), 20) == ((0, 0, -5), "+z") and aim({(0, 0, -5): "a"}, (0.5, 0.5, 0.5), (0, 0, -3), 4) is None and aim({(3, 2, 0): "a"}, (0.5, 0.5, 0.5), (3, 2, 0), 20)[0] == (3, 2, 0) and aim({(-3, 0, 0): "a"}, (0.5, 0.5, 0.5), (-1, 0, 0), 9) == ((-3, 0, 0), "+x")
''')

part("game_brain", "Player that thinks ahead", "আগে ভেবে খেলা (গেমের বুদ্ধি)", "Game", "", "",
'''
def best_move(board, moves, play, worth, mine: bool = True, depth: int = 9)
def life(alive: set[tuple[int, int]]) -> set[tuple[int, int]]
best_move works for every game of two players: moves(board, mine) gives the list of possible moves, play(board, move, mine) a new board, worth(board) a number (large is good for me) or None while the game goes on. It gives the best move for the one whose turn it is (mine: me, else the other one, who wants it small), looking `depth` moves ahead with alpha-beta; at the end of the depth a game that goes on counts 0. Among equally good ones the first. A win that comes sooner is better, a loss that comes later too. None when there are no moves or the game is over.
life: one step of Conway's game of life on a plane without end.
''',
'''
import random
W = [(0, 1, 2), (3, 4, 5), (6, 7, 8), (0, 3, 6), (1, 4, 7), (2, 5, 8), (0, 4, 8), (2, 4, 6)]
moves = lambda b, me: [i for i, c in enumerate(b) if c == "."]
play = lambda b, m, me: b[:m] + ("X" if me else "O") + b[m + 1:]
def worth(b):
    for l in W:
        s = "".join(b[i] for i in l)
        if s == "XXX": return 1
        if s == "OOO": return -1
    return 0 if "." not in b else None
r = random.Random(26)
for first in [True, False] * 4:
    b, me = "." * 9, first
    if not first: b, me = play(b, r.choice(moves(b, 0)), False), True
    while worth(b) is None:
        b = play(b, best_move(b, moves, play, worth, True) if me else r.choice(moves(b, 0)), me); me = not me
    assert worth(b) >= 0, b
assert best_move("XX.OO....", moves, play, worth) == 2 and best_move("XX.OO....", moves, play, worth, False) == 5 and best_move("XXXOO....", moves, play, worth) is None
count = [0]
def counted(b): count[0] += 1; return worth(b)
best_move("." * 9, moves, play, counted); assert count[0] < 120000, "it looks at too much: cut off what cannot matter"
glider = {(1, 0), (2, 1), (0, 2), (1, 2), (2, 2)}; g = glider
for _ in range(4): g = life(g)
assert g == {(x + 1, y + 1) for x, y in glider} and life(set()) == set() and life({(0, 0), (1, 0), (2, 0)}) == {(1, -1), (1, 0), (1, 1)}
''')
