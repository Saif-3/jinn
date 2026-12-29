"""Looks through the camera for hands and tells their 21 joints; for a moment also for a face, when asked.

Runs as its own program in its own Python (MediaPipe is heavy), started by hands.py and ended
with it. A picture lives in memory for a moment and is never written or sent; only the places
of the joints, numbers between 0 and 1, go to standard output, one line for each picture.
A face becomes 128 numbers from which no picture can be drawn; face.py compares them on this laptop.
Models: MediaPipe Hand Landmarker by Google (Apache-2.0), YuNet (MIT) and SFace (Apache-2.0) from OpenCV Zoo.
"""

import base64
import json
import os
import sys
import threading
import time


def tell(**what) -> None:
    sys.stdout.write(json.dumps(what, separators=(",", ":")) + "\n")
    sys.stdout.flush()


class Faces:
    """Finds faces, how the head is turned, and what makes a face this one."""

    def __init__(self, folder: str):
        import cv2

        self.cv = cv2
        self.find = cv2.FaceDetectorYN.create(os.path.join(folder, "face_detection_yunet_2023mar.onnx"), "", (320, 240), 0.8, 0.3, 20)
        self.know = None
        self.folder = folder

    def see(self, picture, deep: bool) -> list[dict]:
        cv, (high, wide) = self.cv, picture.shape[:2]
        k = 320 / wide
        small = cv.resize(picture, (320, round(high * k)))
        self.find.setInputSize((small.shape[1], small.shape[0]))
        _, rows = self.find.detect(small)
        out = []
        for row in rows if rows is not None else ():
            row = row.copy()
            row[:14] /= k
            eyes, nose = (row[4:6] + row[6:8]) / 2, row[8:10]
            apart = max(1.0, float(((row[4:6] - row[6:8]) ** 2).sum() ** 0.5))
            one = {"box": [round(float(v), 3) for v in (row[0] / wide, row[1] / high, row[2] / wide, row[3] / high)], "sure": round(float(row[14]), 3), "turn": round(float(nose[0] - eyes[0]) / apart, 3), "up": round(float(nose[1] - eyes[1]) / apart, 3)}
            if deep:
                if self.know is None:
                    self.know = cv.FaceRecognizerSF.create(os.path.join(self.folder, "face_recognition_sface_2021dec.onnx"), "")
                face = self.know.alignCrop(picture, row)
                told = self.know.feature(face).flatten()
                one["print"] = [round(float(v), 4) for v in told / (float((told**2).sum()) ** 0.5 + 1e-9)]
                one["light"] = round(float(face.mean()))
                one["sharp"] = round(float(cv.Laplacian(cv.cvtColor(face, cv.COLOR_BGR2GRAY), cv.CV_64F).var()))
            out.append(one)
        return sorted(out, key=lambda f: -f["box"][2])


LOOK = [0.0]  # until when faces are looked at closely
SHOW = [0.0]  # until when he wants to see himself: small pictures go to Jinn's own page, as in a mirror, and nowhere else


def mirror(picture) -> str:
    """What he sees of himself while he learns: small, the other way round, never written down."""
    import cv2

    small = cv2.flip(cv2.resize(picture, (400, round(400 * picture.shape[0] / picture.shape[1])), interpolation=cv2.INTER_AREA), 1)
    good, coded = cv2.imencode(".jpg", small, [cv2.IMWRITE_JPEG_QUALITY, 62])
    return base64.b64encode(coded.tobytes()).decode() if good else ""


def ways(source: str) -> list[tuple]:
    """In which order a camera is tried. The older way to a camera (DirectShow) opens in a second, the standard one (Media
    Foundation) needs up to twenty, but some new cameras only know that one. The first number may also be an infrared
    camera or a virtual one that opens and never gives a picture."""
    import cv2

    if not source.isdigit():
        return [(source,)]
    number = int(source)
    if sys.platform != "win32":
        return [(number,)]
    return [(n, way) for n in (number, number + 1, number + 2) for way in (cv2.CAP_DSHOW, cv2.CAP_MSMF)]


def opened(way: tuple):
    """One camera, small and quick, or None when no picture comes out of it."""
    os.environ.setdefault("OPENCV_VIDEOIO_MSMF_ENABLE_HW_TRANSFORMS", "0")  # else Windows needs twenty seconds for it
    import cv2

    camera = cv2.VideoCapture(*way)
    if camera.isOpened() and isinstance(way[0], int):
        # Before the first picture: a camera that already runs is stopped and started again for every one of these.
        for what, value in ((cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG")), (cv2.CAP_PROP_FRAME_WIDTH, 640), (cv2.CAP_PROP_FRAME_HEIGHT, 480), (cv2.CAP_PROP_FPS, 30), (cv2.CAP_PROP_BUFFERSIZE, 1)):
            camera.set(what, value)
    if camera.isOpened() and (not isinstance(way[0], int) or any(camera.read()[0] for _ in range(8))):
        return camera
    camera.release()
    return None


class Newest:
    """Takes pictures all the time in a thread of its own and keeps only the last one. However long the hands take to be
    found, what is looked at is always now, and never a queue of old pictures. A camera that falls silent is opened again."""

    SILENT = 2.5  # seconds without a picture
    TRIES = 6

    def __init__(self, source: str):
        self.source, self.live = source, source.isdigit()
        self.picture, self.number, self.at = None, 0, time.monotonic()
        self.pace, self.how, self.again, self.error = 0.0, "", 0, ""
        self.fresh = threading.Condition()
        self.turn = 0  # a thread that hangs inside a driver is left behind and a new one started
        self.good: tuple | None = None
        self.begin()

    def begin(self) -> None:
        self.turn += 1
        self.at = time.monotonic()
        threading.Thread(target=self._run, args=(self.turn,), daemon=True).start()

    def _run(self, turn: int) -> None:
        camera = None
        for way in sorted(ways(self.source), key=lambda w: w != self.good):
            if turn != self.turn:
                return
            self.at = time.monotonic() + 20  # opening may take that long
            if (camera := opened(way)) is not None:
                self.good, self.how = way, {700: "dshow", 1400: "msmf"}.get(way[1] if len(way) > 1 else 0, "")
                break
        if camera is None:
            self.error = "The camera could not be opened. Another program may be using it"
            with self.fresh:
                self.fresh.notify_all()
            return
        self.at, bad, last = time.monotonic(), 0, 0.0
        while turn == self.turn:
            good, picture = camera.read()
            now = time.monotonic()
            if not good:
                bad += 1
                if not self.live:  # a film is over
                    self.error = "The camera stopped"
                    with self.fresh:
                        self.fresh.notify_all()
                    break
                if bad > 30:
                    break  # look() sees the silence and opens it again
                time.sleep(0.03)
                continue
            bad, self.pace, last = 0, self.pace * 0.92 + (now - last) * 0.08 if last else 0.033, now
            with self.fresh:
                self.picture, self.at = picture, now
                self.number += 1
                self.fresh.notify_all()
            if not self.live:
                time.sleep(1 / 30)
        camera.release()

    def look(self, seen: int, wait: float = 1.0):
        """The newest picture after number "seen": (number, when, picture), or None when there is none yet."""
        with self.fresh:
            self.fresh.wait_for(lambda: self.number != seen or self.error, wait)
            if self.number != seen:
                self.again = 0
                return self.number, self.at, self.picture
        if not self.error and time.monotonic() - self.at > self.SILENT:
            self.again += 1
            if self.again > self.TRIES:
                self.error = "The camera gives no more pictures. Another program may have taken it"
            else:
                self.begin()
        return None


class Teller:
    """Writes in a thread of its own, and when Jinn is slow to read only the newest place of the hands counts."""

    def __init__(self) -> None:
        self.there, self.next = threading.Condition(), None
        threading.Thread(target=self._run, daemon=True).start()

    def __call__(self, **what) -> None:
        with self.there:
            if self.next:  # these two come now and then, and must not get lost
                for name in ("faces", "shot"):
                    if name in self.next and name not in what:
                        what[name] = self.next[name]
            self.next = what
            self.there.notify()

    def _run(self) -> None:
        while True:
            with self.there:
                self.there.wait_for(lambda: self.next is not None)
                what, self.next = self.next, None
            tell(**what)


def _lines():
    """What Jinn says to this program, line by line, until Jinn is gone.

    On Windows a thread that waits inside a read keeps the pipe locked, and every library that is loaded meanwhile looks at the
    same pipe and waits too: OpenCV was never loaded, the camera never opened, and nothing said why (29 Dec 2026).
    So there the pipe is only looked at, and read when something lies in it."""
    if sys.platform != "win32":
        yield from sys.stdin
        return
    import ctypes
    import msvcrt

    kernel, there = ctypes.windll.kernel32, ctypes.c_ulong()
    kernel.PeekNamedPipe.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
    pipe, rest = msvcrt.get_osfhandle(0), b""
    while kernel.PeekNamedPipe(pipe, None, 0, None, ctypes.byref(there), None):
        if not there.value:
            time.sleep(0.05)
            continue
        *whole, rest = (rest + os.read(0, there.value)).split(b"\n")
        yield from (line.decode("utf-8", "replace") for line in whole)


def _listen() -> None:
    for line in _lines():
        word, _, value = line.strip().partition(" ")
        if word == "look":
            LOOK[0] = time.monotonic() + min(20.0, float(value or 3))
        elif word == "show":
            SHOW[0] = time.monotonic() + min(600.0, float(value or 0))
    os._exit(0)  # Jinn is gone


def only_faces(camera: Newest, faces: Faces, seconds: float) -> int:
    until, seen = 0.0, 0
    while not camera.error:
        if not (new := camera.look(seen)):
            continue
        until = until or time.monotonic() + seconds
        if time.monotonic() > max(until, LOOK[0]):
            return 0
        seen, _, picture = new
        shot = {"shot": mirror(picture)} if time.monotonic() < SHOW[0] else {}
        tell(faces=faces.see(picture, True), dark=bool(picture.mean() < 22), **shot)
    tell(error=camera.error)
    return 1


def main(model: str, source: str, only: str = "") -> int:
    from system.speed import full_speed  # this program runs with another Python, beside Jinn's

    full_speed(first=True)
    threading.Thread(target=_listen, daemon=True).start()
    import cv2

    cv2.setNumThreads(2)  # the small work here does not get quicker with more, and the others wait for it
    folder = os.environ.get("JINN_FACES", os.path.join(os.path.dirname(os.path.dirname(model)), "face"))
    if only:
        return only_faces(Newest(source), Faces(folder), float(only))
    import mediapipe as mp
    from mediapipe.tasks.python import BaseOptions, vision

    try:
        faces = Faces(folder)
    except cv2.error:
        faces = None  # that part is not installed
    make = lambda on: vision.HandLandmarkerOptions(  # noqa: E731
        base_options=BaseOptions(model_asset_path=model, delegate=on), running_mode=vision.RunningMode.VIDEO, num_hands=2,
        min_hand_detection_confidence=0.6, min_hand_presence_confidence=0.6, min_tracking_confidence=0.6,
    )  # fmt: skip
    finder, on = None, "processor"
    if os.environ.get("JINN_HANDS_GPU") == "yes":  # the graphics do it for a quarter of the processor's work
        try:
            finder, on = vision.HandLandmarker.create_from_options(make(BaseOptions.Delegate.GPU)), "graphics"
        except (RuntimeError, ValueError, NotImplementedError):
            finder = None
    with finder or vision.HandLandmarker.create_from_options(make(BaseOptions.Delegate.CPU)) as finder:
        camera, send = Newest(source), Teller()  # only now: a picture is not taken before somebody can look at it
        started = seen = told = time.monotonic()
        number = count = dark = looked = stamp = 0
        cost, high = 0.0, 0.0
        while not camera.error:
            if not (new := camera.look(number)):
                continue
            number, at, picture = new
            now = time.monotonic()
            if not count:
                tell(ready=True, on=on, how=camera.how)
            count += 1
            busy = now < SHOW[0] or now < LOOK[0]
            if now - seen > 4 and not busy and count % 3:  # nobody shows a hand: look less often and stay cool
                continue
            seen_faces = None
            # Faces cost as much as the hands. While a hand is up, its smooth way counts more than who sits there.
            if faces and now - high > (0.12 if now < LOOK[0] else 0.8 if now - seen < 1 else 0.3):
                seen_faces, high = faces.see(picture, now < LOOK[0]), now
            shot = {}
            if now < SHOW[0] and now - looked > 1 / 16:
                shot, looked = {"shot": mirror(picture)}, now
            picture = cv2.cvtColor(cv2.flip(picture, 1), cv2.COLOR_BGR2RGB)  # as in a mirror
            if count % 60 == 0:
                dark = dark + 1 if picture.mean() < 18 else 0
            tall = picture.shape[0] / picture.shape[1]
            if picture.shape[1] > 700:  # a camera that knows no small picture
                picture = cv2.resize(picture, (640, round(640 * tall)), interpolation=cv2.INTER_AREA)
            stamp = max(stamp + 1, int((at - started) * 1000)) if at > started else stamp + 1
            found = finder.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=picture), stamp)
            hands = [[[round(p.x, 4), round(p.y, 4)] for p in hand] for hand in found.hand_landmarks]
            if hands:
                seen = now
            # The finder names a hand as it stands in the picture, and the picture is a mirror: his right hand is a left one there.
            # Measured on 28 Dec 2026 with drawn left and right hands, palm and back: the names were wrong all eight times.
            sides = ["Left" if one[0].category_name == "Right" else "Right" for one in found.handedness]
            done = time.monotonic()
            cost = cost * 0.9 + (done - now) * 100 if cost else (done - now) * 1000
            send(hands=hands, sides=sides, **shot, age=round(done - at, 3), tall=round(tall, 3), ms=round((done - now) * 1000), **({"dark": True} if dark > 1 else {}), **({} if seen_faces is None else {"faces": seen_faces}))
            if done - told > 10:  # for the report: what this camera really does on this computer
                told = done
                print(f"camera {camera.how or 'usual'}: {1 / max(0.001, camera.pace):.0f} pictures a second, {cost:.0f} ms for each on the {on}, {done - at:.3f} s old, opened again {camera.turn - 1} times", file=sys.stderr, flush=True)
        time.sleep(0.1)
        tell(error=camera.error)
        return 1


if __name__ == "__main__":
    code = main(*sys.argv[1:4])
    sys.stdout.flush()
    os._exit(code)  # a thread that hangs inside a driver would keep the camera's light on
