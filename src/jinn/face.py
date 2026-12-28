"""Who sits in front of the laptop: Saif, or somebody else.

It is off until he teaches Jinn his face. Then the camera looks for about two seconds when a talk
begins, not all the time. Nothing but numbers is kept (128 for each view of his face, readable for
him alone, on this laptop), no picture, and never anything of another person: a guest is only "not
Saif". A guest is asked who he is and may talk, but nothing on the laptop is opened, changed or
told to him.

This is manners, not a lock. A good photograph of him could pass, and twins or bad light can fool
it. When Jinn is not sure it says nothing and stays Saif's, because it must never shut him out.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import subprocess
import time
import unicodedata
from pathlib import Path

from .system import place
from .hands import CAMERA, HANDS, MODEL, PYTHON
from .settings import SETTINGS
from .tools import ToolError

FOLDER = Path(os.environ.get("JINN_FACE", place.DATA / "face"))
MODELS = Path(os.environ.get("JINN_FACES", place.DATA / "models/face"))
HIM = 0.40  # as like as this in two pictures: it is he. Measured, see docs/jinn/DESIGN.md
OTHER = 0.22  # less than this in every one of five good pictures: somebody else
AGAIN = 90  # seconds until it looks again in a talk
VIEWS = [
    ("Look straight at the screen", "সোজা স্ক্রিনের দিকে তাকান", lambda f: abs(f["turn"]) < 0.16),
    ("Turn your head a little to one side", "মাথা একটু একপাশে ঘোরান", lambda f: 0.16 < abs(f["turn"]) < 0.7),
    ("Now a little to the other side", "এবার একটু অন্য পাশে", lambda f: 0.16 < abs(f["turn"]) < 0.7),
    ("Come a little closer, or lean back", "একটু কাছে আসুন, বা একটু পেছনে যান", lambda f: abs(f["turn"]) < 0.3),
]
_nfc = lambda text: unicodedata.normalize("NFC", text)  # noqa: E731


def installed() -> bool:
    return PYTHON.exists() and all((MODELS / n).is_file() for n in ("face_detection_yunet_2023mar.onnx", "face_recognition_sface_2021dec.onnx"))


def like(one: list[float], known: list[list[float]]) -> float:
    """How alike a face is to the views that are known: the mean of the two best."""
    best = sorted((sum(a * b for a, b in zip(one, k)) for k in known), reverse=True)[:2]
    return sum(best) / len(best) if best else 0.0


def good(face: dict) -> bool:
    """Clear, near and turned to the screen: only such a picture may say "somebody else"."""
    return face.get("sure", 0) > 0.86 and face["box"][2] > 0.11 and abs(face.get("turn", 0)) < 0.3 and 45 < face.get("light", 100) < 225 and "print" in face


def judge(pictures: list[dict], known: list[list[float]]) -> str:
    """owner, other, unsure, nobody or dark. pictures: what the camera program told, one for each."""
    seen = [p["faces"][0] for p in pictures if p.get("faces")]
    if not seen:
        return "dark" if sum(bool(p.get("dark")) for p in pictures) > len(pictures) / 2 else "nobody"
    alike = [(like(f["print"], known), f) for f in seen if "print" in f]
    if sum(a >= HIM for a, _ in alike) >= 2:
        return "owner"
    fair = [a for a, f in alike if good(f)]
    return "other" if len(fair) >= 5 and max(a for a, _ in alike) < OTHER else "unsure"


class Shake:
    """A shaken head: to one side, the other and back, within a second and a half. It means no or stop,
    and nothing more. Nodding means nothing to Jinn: no gesture may ever say yes."""

    def __init__(self) -> None:
        self.ways: list[tuple[float, int]] = []
        self.middle: float | None = None
        self.last = -9.0

    def __call__(self, turn: float, now: float) -> bool:
        self.middle = turn if self.middle is None else self.middle + 0.06 * (turn - self.middle)
        side = 1 if turn - self.middle > 0.15 else -1 if turn - self.middle < -0.15 else 0
        if side and (not self.ways or self.ways[-1][1] != side):
            self.ways.append((now, side))
        self.ways = [w for w in self.ways if now - w[0] < 1.5]
        if len(self.ways) >= 3 and now - self.last > 2:
            self.last, self.ways = now, []
            return True
        return False


class Face:
    def __init__(self) -> None:
        self.who = ""  # "", owner or guest
        self.name = ""  # what a guest calls himself, only for this talk
        self.asked = False
        self.talk: list[dict] = []
        self.trusted = 0.0  # until then he has said "it is me", and nothing is looked at
        self._looked = 0.0
        self._took: list[dict] | None = None
        self._lock = asyncio.Lock()
        self.shake = Shake()
        HANDS.faces = self._from_hands

    # ── What is known of him ──
    @property
    def prints(self) -> list[list[float]]:
        try:
            return json.loads((FOLDER / "him.json").read_text("utf-8"))["prints"]
        except (OSError, ValueError, KeyError):
            return []

    def keep(self, prints: list[list[float]]) -> None:
        FOLDER.mkdir(parents=True, exist_ok=True, mode=0o700)
        draft = FOLDER / "him.new"
        with open(os.open(draft, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as out:
            json.dump({"made": int(time.time()), "prints": prints}, out)
        draft.replace(FOLDER / "him.json")

    def forget(self) -> None:
        (FOLDER / "him.json").unlink(missing_ok=True)
        SETTINGS.set("face", False)
        self.who = self.name = ""

    def shown(self) -> dict:
        return {"installed": installed(), "learned": bool(self.prints), "on": SETTINGS["face"], "who": self.who, "name": self.name}

    # ── Looking ──
    def _from_hands(self, faces: list[dict]) -> None:
        """While hand control is on, its camera program tells about faces too."""
        if self._took is not None:
            self._took.append({"faces": faces})
        if faces and self.shake(faces[0]["turn"], time.monotonic()):
            HANDS.event = [HANDS.event[0] + 1, "shake", 0]

    async def pictures(self, seconds: float, mirror: bool = False):
        """What the camera sees, one after the other; the camera goes off again behind it.
        mirror: with a small picture of himself for the page, so that he can place himself."""
        if HANDS.on:
            self._took, until = [], time.monotonic() + seconds
            HANDS.tell(f"look {seconds}")
            if mirror:
                HANDS.tell(f"show {seconds}")
            shots = -1
            try:
                n = 0
                while time.monotonic() < until + 0.3:
                    while n < len(self._took):
                        yield self._took[n]
                        n += 1
                    if mirror and HANDS.view.get("shots", -1) != shots and HANDS.view.get("shot"):
                        shots = HANDS.view["shots"]
                        yield {"shot": HANDS.view["shot"]}
                    await asyncio.sleep(0.05)
            finally:
                self._took = None
            return
        if not installed():
            raise ToolError("The part that knows faces is not installed")
        program = await asyncio.create_subprocess_exec(
            str(PYTHON), str(Path(__file__).with_name("hand_camera.py")), str(MODEL), CAMERA, str(seconds),
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, limit=2**20, env=os.environ | {"JINN_FACES": str(MODELS)},
        )  # fmt: skip
        try:
            if mirror:
                program.stdin.write(f"show {seconds}\n".encode())
                await program.stdin.drain()
            async for line in program.stdout:
                told = json.loads(line)
                if "error" in told:
                    raise ToolError(told["error"])
                yield told
        finally:
            if program.returncode is None:
                program.kill()
            await program.wait()

    async def look(self, force: bool = False) -> str:
        """One look at who is there. Returns owner, other, unsure, nobody, dark, or "" when it need not look."""
        now = time.monotonic()
        known = self.prints
        if not known or not SETTINGS["face"] or now < self.trusted or not force and self._looked and now - self._looked < AGAIN:
            return ""
        if self._lock.locked():
            return ""
        async with self._lock:
            self._looked = now
            took: list[dict] = []
            async for picture in self.pictures(2.6):
                took.append(picture)
                if judge(took, known) == "owner":
                    break
            said = judge(took, known)
        if said == "owner":
            self.who, self.name, self.asked, self.talk = "owner", "", False, []
        elif said == "other" and self.who != "guest":
            self.who, self.name, self.asked, self.talk = "guest", "", False, []
        return said

    def me(self) -> None:
        """He says on the screen that it is he: believed for ten minutes."""
        self.trusted = time.monotonic() + 600
        self.who, self.name, self.asked, self.talk = "owner", "", False, []

    async def learn(self):
        """Tells the page what he should do next, until every view is there. Meanwhile he sees himself and is
        told at once what is wrong: too far, too dark, turned the wrong way."""
        prints: list[list[float]] = []
        sides: list[float] = []
        async with self._lock:
            for number, (english, bangla, fits) in enumerate(VIEWS):
                yield {"type": "step", "n": number, "of": len(VIEWS), "say": english, "bn": bangla}
                views: list[list[float]] = []
                why = "I saw no face. Is there enough light?"
                async for picture in self.pictures(14.0, mirror=True):
                    if "faces" not in picture:
                        yield {"type": "see", "shot": picture["shot"]}
                        continue
                    faces = picture.get("faces") or []
                    advice = _advice(picture, number, sides)
                    yield {"type": "see", "shot": picture.get("shot"), "box": faces[0]["box"] if faces else None, "turn": faces[0]["turn"] if faces else 0, "good": not advice, "say": advice[0] if advice else english, "bn": advice[1] if advice else bangla, "have": len(views)}
                    if len(faces) > 1 and faces[1]["box"][2] > 0.5 * faces[0]["box"][2]:
                        why = "There is more than one face. Please be alone for a moment."
                        continue
                    if not faces or "print" not in faces[0]:
                        continue
                    face = faces[0]
                    if number == 2 and sides and face["turn"] * sides[0] > 0:
                        why = "Please turn to the other side."
                        continue
                    if not fits(face) or face["sure"] < 0.85 or face["box"][2] < 0.1 or not 40 < face["light"] < 230:
                        why = "Your face was too far away, too dark, or turned another way."
                        continue
                    if prints and like(face["print"], prints[:2]) < 0.3:
                        why = "That did not look like the same person."
                        continue
                    views.append(face["print"])
                    if number == 1:
                        sides.append(face["turn"])
                    if len(views) >= 6:
                        break
                if len(views) < 3:
                    yield {"type": "end", "good": False, "say": why}
                    return
                prints += [views[0], views[len(views) // 2], views[-1]]
        await asyncio.to_thread(self.keep, prints)
        SETTINGS.set("face", True)
        self.me()
        self.trusted = 0.0
        yield {"type": "end", "good": True, "say": "Now I know your face.", "bn": "এখন আমি আপনার মুখ চিনি।"}

    # ── A guest ──
    def greeting(self, bengali: bool) -> str:
        self.asked = True
        return "আপনাকে চিনতে পারলাম না। আপনার পরিচয়টা বলবেন?" if bengali else "I do not know you yet. Who are you?"

    async def answer_guest(self, text: str, bengali: bool, emit) -> str:
        """Talks with somebody who is not Saif: no tools, nothing remembered, nothing about him told."""
        from . import brain

        if not self.asked:
            said = self.greeting(bengali)
        elif not self.name and (name := called(text)):
            self.name = name
            said = f"পরিচিত হয়ে ভালো লাগলো, {name}। আমি সাইফের জিন। আপনার সাথে গল্প করতে পারি, কিন্তু ওর ল্যাপটপে কিছু খুলব না বা বদলাব না।" if bengali else f"Nice to meet you, {name}. I am Saif's Jinn. I can talk with you, but I open and change nothing on his laptop for anybody else."
        else:
            system = (
                f"You are Jinn, the assistant on Saif's laptop. The person talking now is not Saif but a guest{' called ' + self.name if self.name else ', who has not said his name'}. Be friendly and short, one to three spoken sentences. "
                "You have no tools now: you cannot open, play, find, send or change anything for a guest; if he wants that, say kindly that only Saif can ask for it. Tell nothing about Saif, his files, habits or plans. "
                f"Answer in {'everyday spoken Bengali in Bengali script' if bengali else 'English'}."
            )
            said, key = "", brain.nvidia_key()
            self.talk = [*self.talk[-8:], {"role": "user", "content": text[:1500]}]
            if key:
                try:
                    async for piece in brain._nvidia([{"role": "system", "content": system}, *self.talk], key, False, False, plain=True):
                        if isinstance(piece, str):
                            said += piece
                            await emit({"type": "delta", "text": piece})
                except brain.BrainError:
                    pass
            if said.strip():
                self.talk.append({"role": "assistant", "content": said.strip()})
                return said.strip()
            said = "এটা শুধু সাইফ বললে করতে পারি।" if bengali else "I can only do that for Saif."
        await emit({"type": "delta", "text": said})
        return said


def _advice(picture: dict, number: int, sides: list[float]) -> tuple[str, str] | None:
    """One short word about what is wrong now, or None when this view is good."""
    faces = picture.get("faces") or []
    if picture.get("dark"):
        return "It is too dark. Turn a light on", "খুব অন্ধকার। একটা আলো জ্বালান"
    if not faces:
        return "I do not see your face. Come into the middle", "মুখ দেখতে পাচ্ছি না। মাঝখানে আসুন"
    if len(faces) > 1 and faces[1]["box"][2] > 0.5 * faces[0]["box"][2]:
        return "There are two faces. Please be alone for a moment", "দুটো মুখ দেখছি। একটু একা থাকুন"
    face = faces[0]
    x, y, w, h = face["box"]
    middle = x + w / 2
    if w < 0.16:
        return "Come closer", "আরেকটু কাছে আসুন"
    if w > 0.62:
        return "Move back a little", "একটু পেছনে যান"
    if not 0.24 < middle < 0.76:
        return "Move into the middle", "মাঝখানে আসুন"
    if y < 0.02 or y + h > 1.02:
        return "Your whole face should be in the picture", "পুরো মুখটা ছবিতে আনুন"
    if face.get("light") is not None and not 40 < face["light"] < 230:
        return ("Too little light on your face", "মুখে আলো কম") if face["light"] <= 40 else ("Too much light behind the camera", "আলো বেশি")
    if number == 2 and sides and face["turn"] * sides[0] > 0:
        return "Now the other side", "এবার অন্য পাশে"
    if not VIEWS[number][2](face):
        if number in (1, 2):
            return ("Turn a little further", "আরেকটু ঘোরান") if abs(face["turn"]) < 0.3 else ("A little less", "একটু কম ঘোরান")
        return "Look straight at the screen", "সোজা স্ক্রিনের দিকে তাকান"
    return None


_NAME = re.compile(_nfc(r"(?i)\b(?:i am|i'm|im|my name is|this is|call me|name's)\s+([a-z][a-z'-]{1,20}(?: [a-z][a-z'-]{1,20})?)|(?:আমি|আমার নাম)(?: হলো| হচ্ছে)? ([\u0980-\u09ff]{2,20}(?: [\u0980-\u09ff]{2,20})?)"))
_NO_NAME = re.compile(_nfc(r"(?i)^(?:not|a|an|the|here|just|his|her|fine|good|sorry|going|looking|trying|very|so|saif'?s?|বলছি|একজন|ওর|তার|এখানে|সাইফের|ভালো|জানি|চাই|কে|তো)\b"))


def called(text: str) -> str:
    """The name in "I am Rafi" or "আমার নাম রাফি"; one or two words alone are a name as well."""
    text = _nfc(text).strip(" .!?।")
    found = _NAME.search(text)
    name = (found[1] or found[2]) if found else text if re.fullmatch(r"[A-Za-z\u0980-\u09ff'-]{2,20}(?: [A-Za-z\u0980-\u09ff'-]{2,20})?", text) else ""
    name = re.sub(_nfc(r"(?i)\s+(?:and|from|here|বলছি|এসেছি|ভাই)$"), "", name)
    return "" if _NO_NAME.match(name) else name.title() if name.isascii() else name


FACE = Face()
