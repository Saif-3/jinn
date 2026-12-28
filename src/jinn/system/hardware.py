"""What this computer is made of, and how a brain runs best on it. Nothing is assumed: it is looked up once and
then measured with the brain itself, because every laptop is different. On the one Jinn was made on, two threads
are faster than eight, and the built-in graphics are slower than the processor.
"""

from __future__ import annotations

import functools
import json
import subprocess
import time
import urllib.request
from pathlib import Path

from . import machine
from .place import DATA, WINDOWS

FILE = DATA / "hardware.json"


@functools.lru_cache(maxsize=1)
def graphics() -> tuple[str, float]:
    """The graphics card with its own memory, and how many gigabytes. Built-in graphics do not count."""
    try:
        done = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=8, **machine.NO_WINDOW)
        if done.returncode == 0 and done.stdout.strip():
            name, size = done.stdout.strip().splitlines()[0].rsplit(",", 1)
            return name.strip(), int(size) / 1024
    except (OSError, ValueError, subprocess.TimeoutExpired):
        pass
    best = ("", 0.0)
    if WINDOWS:
        import winreg

        root = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
        for n in range(12):
            try:
                with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, rf"{root}\{n:04d}") as key:
                    name, size = winreg.QueryValueEx(key, "DriverDesc")[0], winreg.QueryValueEx(key, "HardwareInformation.qwMemorySize")[0]
                if size / 2**30 > max(2.5, best[1]):
                    best = (str(name), size / 2**30)
            except (OSError, TypeError):
                continue
    else:
        for told in Path("/sys/class/drm").glob("card*/device/mem_info_vram_total"):  # AMD
            try:
                if (size := int(told.read_text()) / 2**30) > max(2.5, best[1]):
                    best = ("AMD graphics", size)
            except (OSError, ValueError):
                continue
    return best


def cores() -> int:
    import psutil

    return psutil.cpu_count(logical=False) or 2


@functools.lru_cache(maxsize=1)
def fast() -> int:
    """The quick cores. In a mixed processor only those carry two threads each, so the two counts tell them apart:
    six cores with eight threads are two quick ones and four slow ones."""
    import psutil

    real, threads = cores(), psutil.cpu_count() or 2
    return max(1, threads - real if real < threads < 2 * real else real)


def threads(work: str) -> int:
    """How many threads an ear, a voice or a small helper gets here. Few on a small laptop, where more of them only
    wait for the slow cores and heat it; more on a large one, where they make the answer quicker."""
    quick = fast()
    return {"ears": max(1, min(4, quick)), "voice": max(2, min(6, quick + 1)), "small": max(1, min(2, quick))}.get(work, 2)


def keep() -> str:
    """How long a brain stays in memory after its last word: long where there is plenty, short where it is needed."""
    now = machine.memory()
    total, free = now["total"] / 2**30, now["free"] / 2**30
    return "30m" if total > 30 and free > 8 else "75s" if total < 10 or free < 3 else "4m"


def hands_on_graphics() -> bool:
    """May the graphics look for his hands? Built-in ones do it as fast as the processor, for a quarter of its work
    (28 Dec 2026: 5.4 instead of 20.5 ms of processor for each picture). Only where this failed before it may not."""
    return not WINDOWS and any(Path("/dev/dri").glob("renderD*")) and _told().get("hands") != "processor"


def hands_on_processor() -> None:
    _keep({"hands": "processor"})


def advice() -> dict[str, str]:
    """What each brain is on this computer: "best" for it, "fits", or "large"."""
    memory, card = machine.memory()["total"] / 2**30, graphics()[1]
    room = max(card, memory * 0.55)
    fits = {name: "fits" if need <= room else "large" for name, need in (("qwen", 3), ("gemma", 5.6), ("qwen4b", 5), ("qwen9b", 9))}
    fits["qwen9b" if card >= 8 or memory >= 60 else "gemma" if fits["gemma"] == "fits" else "qwen"] = "best"
    return fits


def _told() -> dict:
    try:
        told = json.loads(FILE.read_text("utf-8"))
        return told if told.get("made_for") == [machine.processor(), graphics()[0]] else {}
    except (OSError, ValueError, AttributeError):
        return {}


def options(model: str = "") -> dict:
    """How Ollama is to run this brain: what was measured here, or a careful guess until then."""
    tuned = _told().get("tuned", {})
    if found := tuned.get(model) or next(iter(tuned.values()), None):
        return {k: found[k] for k in ("num_gpu", "num_thread") if k in found}
    return {} if graphics()[1] >= 4 else {"num_gpu": 0, "num_thread": max(2, min(6, cores() // 3))}  # with a card Ollama finds the way itself


def _speed(ollama: str, model: str, how: dict) -> float:
    """Words (tokens) a second, for writing; the first call only loads."""
    ask = {"model": model, "prompt": "Count from one to forty in words.", "stream": False, "think": False, "keep_alive": "3m", "options": {"num_ctx": 8192, "num_predict": 48, "temperature": 0, **how}}
    best = 0.0
    for _ in range(2):
        with urllib.request.urlopen(urllib.request.Request(f"{ollama}/api/generate", json.dumps(ask).encode(), {"Content-Type": "application/json"}), timeout=180) as reply:
            said = json.loads(reply.read())
        best = max(best, said.get("eval_count", 0) / max(1, said.get("eval_duration", 1)) * 1e9)
    return round(best, 1)


def tune(ollama: str, model: str) -> dict:
    """Tries the sensible ways and keeps the fastest. Takes a minute or two, once for each brain."""
    ways = [{}] if graphics()[1] >= 4 else []
    ways += [{"num_gpu": 0, "num_thread": n} for n in sorted({2, max(2, cores() // 2), cores()}) if n <= cores()]
    tried = []
    for way in ways:
        try:
            tried.append({**way, "speed": _speed(ollama, model, way)})
        except (OSError, ValueError):
            continue
    if not tried:
        return {}
    best = max(tried, key=lambda w: w["speed"])
    found = {**best, "tried": tried, "time": int(time.time())}
    _keep({"tuned": _told().get("tuned", {}) | {model: found}})
    return found


def _keep(new: dict) -> None:
    told = (_told() or {"made_for": [machine.processor(), graphics()[0]], "tuned": {}}) | new
    FILE.parent.mkdir(parents=True, exist_ok=True)
    FILE.write_text(json.dumps(told, indent=1), "utf-8")


def tuned(model: str) -> bool:
    return model in _told().get("tuned", {})


def shown() -> dict:
    card, size = graphics()
    return {"system": machine.system(), "processor": machine.processor(), "cores": cores(), "fast": fast(), "memory": round(machine.memory()["total"] / 2**30), "graphics": card, "graphics_memory": round(size, 1), "tuned": {m: {k: v for k, v in t.items() if k != "tried"} for m, t in _told().get("tuned", {}).items()}}
