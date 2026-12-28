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


def opened(source: str):
    os.environ.setdefault("OPENCV_VIDEOIO_MSMF_ENABLE_HW_TRANSFORMS", "0")  # else Windows needs twenty seconds for it
    import cv2

    if not source.isdigit():
        return cv2.VideoCapture(source)
    if sys.platform != "win32":
        return cv2.VideoCapture(int(source))
    # The older way to a camera opens in a second, the standard one needs up to twenty, but some new cameras only know that one.
    # The first number may also be an infrared camera or a virtual one that opens and never gives a picture.
    camera = None
    for number, way in ((int(source), cv2.CAP_DSHOW), (int(source), cv2.CAP_MSMF), (int(source) + 1, cv2.CAP_DSHOW), (int(source) + 1, cv2.CAP_MSMF)):
        camera = cv2.VideoCapture(number, way)
        if camera.isOpened() and any(camera.read()[0] for _ in range(5)):
            return camera
        camera.release()
    return camera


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


def only_faces(camera, faces: Faces, seconds: float) -> int:
    until = time.monotonic() + seconds
    while time.monotonic() < max(until, LOOK[0]):
        good, picture = camera.read()
        if not good:
            tell(error="The camera stopped")
            return 1
        shot = {"shot": mirror(picture)} if time.monotonic() < SHOW[0] else {}
        tell(faces=faces.see(picture, True), dark=bool(picture.mean() < 22), **shot)
    return 0


def main(model: str, source: str, only: str = "") -> int:
    threading.Thread(target=_listen, daemon=True).start()
    import cv2

    folder = os.environ.get("JINN_FACES", os.path.join(os.path.dirname(os.path.dirname(model)), "face"))
    camera = opened(source)
    if not camera.isOpened():
        tell(error="The camera could not be opened. Another program may be using it")
        return 1
    if source.isdigit():
        camera.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
        camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        camera.set(cv2.CAP_PROP_FPS, 30)
        camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    if only:
        return only_faces(camera, Faces(folder), float(only))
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
        tell(ready=True, on=on)
        started, seen, count, dark = time.monotonic(), time.monotonic(), 0, 0
        while True:
            if not camera.grab():
                tell(error="The camera stopped")
                return 1
            count += 1
            now = time.monotonic()
            if now - seen > 4 and count % 4 and now > SHOW[0]:  # nobody shows a hand: look less often and stay cool
                continue
            good, picture = camera.retrieve()
            if not good:
                continue
            seen_faces = None
            if faces and (now < LOOK[0] and count % 2 == 0 or count % 4 == 0):
                seen_faces = faces.see(picture, now < LOOK[0])
            shot = {"shot": mirror(picture)} if now < SHOW[0] and count % 2 == 0 else {}
            picture = cv2.cvtColor(cv2.flip(picture, 1), cv2.COLOR_BGR2RGB)  # as in a mirror
            if count % 60 == 0:
                dark = dark + 1 if picture.mean() < 18 else 0
            tall = picture.shape[0] / picture.shape[1]
            found = finder.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=picture), int((now - started) * 1000))
            hands = [[[round(p.x, 4), round(p.y, 4)] for p in hand] for hand in found.hand_landmarks]
            if hands:
                seen = now
            # The finder names a hand as it stands in the picture, and the picture is a mirror: his right hand is a left one there.
            # Measured on 28 Dec 2026 with drawn left and right hands, palm and back: the names were wrong all eight times.
            sides = ["Left" if one[0].category_name == "Right" else "Right" for one in found.handedness]
            tell(hands=hands, sides=sides, **shot, tall=round(tall, 3), ms=round((time.monotonic() - now) * 1000), **({"dark": True} if dark > 1 else {}), **({} if seen_faces is None else {"faces": seen_faces}))


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
