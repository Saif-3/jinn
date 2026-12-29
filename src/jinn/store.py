"""Everything Jinn can be given: its ears, voices, eyes for hands and faces, the brains of this computer
and the library of 3D models. What is there, how large it is, where it comes from and under which
licence, and one button that brings it. Every file comes from its maker's own page, over https, and is
checked against the size that the page tells before it is used.

A model of Ollama that is not in the list can be added by its name (any from https://ollama.com/library).
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import shutil
import tarfile
import time
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import aiohttp

from .system import hardware, place
from .tools import ToolError

MODELS = place.DATA / "models"
_HF = "https://huggingface.co/{}/resolve/main/{}"
_TIME = aiohttp.ClientTimeout(total=None, sock_connect=20, sock_read=90)
_NAME = re.compile(r"[a-z0-9][\w.-]*(?:/[\w.-]+){0,2}(?::[\w.-]+)?", re.I)


@dataclass
class Part:
    id: str
    group: str  # brain, ears, voice, hands, more
    name: str
    about: str
    size: int  # bytes that are fetched, about
    licence: str
    page: str
    folder: str = ""  # below models/
    files: dict[str, str] = field(default_factory=dict)  # its name there: address
    archive: str = ""  # a .tar or .tar.bz2: its files without their folder
    need: bool = False  # without it a main sense of Jinn is missing
    ollama: str = ""
    proof: str = ""  # this file means: it is there
    program: str = ""  # an archive that is there already is not fetched again


def _hf(repo: str, *names: str) -> dict[str, str]:
    return {name.split("=")[0]: _HF.format(repo, name.split("=")[-1]) for name in names}


_SD = "https://github.com/leejet/stable-diffusion.cpp/releases/download/master-1352-400a530/sd-master-400a530-bin-" + ("win-vulkan-x64.zip" if place.WINDOWS else "Linux-Ubuntu-24.04-x86_64-vulkan.zip")
_ESRGAN = "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesrgan-ncnn-vulkan-20220424-" + ("windows.zip" if place.WINDOWS else "ubuntu.zip")
_EXE = ".exe" if place.WINDOWS else ""

PARTS = [
    Part("gemma", "brain", "Gemma 4 E2B", "The brain on this computer: private things, and everything when the internet is away. Good Bangla. Needs 6 GB of free memory", 4_600_000_000, "Gemma terms", "https://ollama.com/library/gemma4", ollama="gemma4:e2b", need=True),
    Part("qwen", "brain", "Qwen 3.5 2B", "The lighter brain, when memory is short", 1_900_000_000, "Apache 2.0", "https://ollama.com/library/qwen3.5", ollama="qwen3.5:2b-q4_K_M"),
    Part("qwen4b", "brain", "Qwen 3.5 4B", "Reasons better than the other two and answers slower. For figures and longer texts. Needs 5 GB of free memory", 3_400_000_000, "Apache 2.0", "https://ollama.com/library/qwen3.5", ollama="qwen3.5:4b-q4_K_M"),
    Part("qwen9b", "brain", "Qwen 3.5 9B", "For a computer with a graphics card of 8 GB or more: the best thinking without the internet", 6_600_000_000, "Apache 2.0", "https://ollama.com/library/qwen3.5", ollama="qwen3.5:9b-q4_K_M"),
    Part("meaning", "brain", "EmbeddingGemma", "Finds what belongs together: its notes, and which tool a wish needs", 621_000_000, "Gemma terms", "https://ollama.com/library/embeddinggemma", ollama="embeddinggemma:300m", need=True),
    Part("bangla-ear", "ears", "Bangla and mixed speech", "Indic-Transcribe-Flex: Bangla with English words in it, as people really talk", 1_705_748_480, "Indic Open Model Licence", "https://huggingface.co/Mvkd2k06/indic-transcribe-flex-onnx", "indic-flex-kv", archive=_HF.format("Mvkd2k06/indic-transcribe-flex-onnx", "variants/int8/indic-transcribe-flex-int8.tar"), proof="encoder.int8.onnx.data", need=True),
    Part("turn", "ears", "Has he finished?", "Smart Turn hears from the melody whether a sentence is over", 8_679_182, "BSD 2-Clause", "https://huggingface.co/pipecat-ai/smart-turn-v3", "indic-flex-kv", _hf("pipecat-ai/smart-turn-v3", "smart-turn.onnx=smart-turn-v3.2-cpu.onnx"), need=True),
    Part("english-ear", "ears", "English speech", "NVIDIA Parakeet Unified, good with South Asian accents and in noisy rooms", 501_143_838, "NVIDIA Open Model Licence", "https://huggingface.co/nvidia/parakeet-unified-en-0.6b", "parakeet-unified-en", archive="https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-nemo-parakeet-unified-en-0.6b-int8-non-streaming.tar.bz2", proof="tokens.txt", need=True),
    Part("second-ear", "ears", "A second Bangla ear", "A small Zipformer whose version of a badly heard word is compared", 74_000_000, "CC BY-SA 4.0", "https://huggingface.co/SayedShaun/bangla-zipformer-onnx", "bangla-zipformer", _hf("SayedShaun/bangla-zipformer-onnx", *(f"{n}.onnx=int8/{n}.onnx" for n in ("encoder", "decoder", "joiner")), "tokens.txt")),
    Part("coughs", "ears", "Cough or word?", "CED tells a cough, a knock and music from a voice", 28_531_989, "Apache 2.0", "https://github.com/k2-fsa/sherpa-onnx", "sherpa-onnx-ced-tiny-audio-tagging-2024-04-19", archive="https://github.com/k2-fsa/sherpa-onnx/releases/download/audio-tagging-models/sherpa-onnx-ced-tiny-audio-tagging-2024-04-19.tar.bz2", proof="model.int8.onnx"),
    Part("english-voice", "voice", "English voices", "Supertonic 3: Grace, Linda, Arthur and Henry", 399_000_000, "OpenRAIL-M", "https://huggingface.co/Supertone/supertonic-3", "supertonic-3", _hf("Supertone/supertonic-3", *(f"onnx/{n}" for n in ("duration_predictor.onnx", "text_encoder.onnx", "vector_estimator.onnx", "vocoder.onnx", "tts.json", "unicode_indexer.json")), *(f"voice_styles/{s}{n}.json" for s in "FM" for n in range(1, 6))), need=True),
    Part("bangla-voice", "voice", "Bangla voices", "Piper: Nodi, Tara, Akash and Rafi", 76_800_000, "CC BY-SA 4.0 (speech data)", "https://huggingface.co/rhasspy/piper-voices", "piper-bn", _hf("rhasspy/piper-voices", *(f"bn_BD-google-medium.onnx{e}=bn/bn_BD/google/medium/bn_BD-google-medium.onnx{e}" for e in ("", ".json"))), need=True),
    Part("hands", "hands", "Hands", "MediaPipe finds the 21 joints of a hand", 7_819_105, "Apache 2.0", "https://ai.google.dev/edge/mediapipe/solutions/vision/hand_landmarker", "hands", {"hand_landmarker.task": "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/latest/hand_landmarker.task"}, need=True),
    Part("face", "hands", "Faces", "YuNet and SFace tell you from somebody else", 38_928_942, "MIT and Apache 2.0", "https://github.com/opencv/opencv_zoo", "face", _hf("opencv/face_detection_yunet", "face_detection_yunet_2023mar.onnx") | _hf("opencv/face_recognition_sface", "face_recognition_sface_2021dec.onnx")),
    Part("sharpen", "more", "Picture sharpener", "Makes small and unclear pictures larger and clearer. Say “make this picture clearer”", 47_000_000, "MIT and BSD 3-Clause", "https://github.com/xinntao/Real-ESRGAN", "sharpen", archive=_ESRGAN, proof=f"realesrgan-ncnn-vulkan{_EXE}"),
    Part("painter", "more", "Picture maker", "Draws pictures out of words, on this computer and free: Z-Image Turbo. For a graphics card of 4 GB or more; without one it takes very long", 6_560_000_000, "Apache 2.0 and MIT", "https://huggingface.co/Tongyi-MAI/Z-Image-Turbo", "painter", _hf("leejet/Z-Image-Turbo-GGUF", "z_image_turbo.gguf=z_image_turbo-Q4_0.gguf") | _hf("unsloth/Qwen3-4B-Instruct-2507-GGUF", "qwen3-4b.gguf=Qwen3-4B-Instruct-2507-Q4_K_M.gguf") | _hf("Comfy-Org/z_image_turbo", "ae.safetensors=split_files/vae/ae.safetensors"), archive=_SD, proof="ae.safetensors", program=f"sd-cli{_EXE}"),
    Part("library", "more", "3D library by name", "The names of 740,000 open 3D models, so that the bench finds exactly what you say. Reads 550 MB once and keeps 180 MB", 550_000_000, "Creative Commons, each model its own", "https://huggingface.co/datasets/allenai/objaverse"),
]
_BY = {part.id: part for part in PARTS}
_DOING: dict[str, dict[str, Any]] = {}  # what is being fetched: {"task", "done", "of", "say", "error"}


def there(part: Part, ollama: set[str]) -> bool:
    if part.ollama:
        return part.ollama in ollama
    if part.id == "library":
        from .library import INDEX

        return INDEX.is_file()
    folder = MODELS / part.folder
    names = [part.proof] if part.proof else list(part.files)
    if part.id == "english-ear" and (MODELS / "parakeet-en/tokens.txt").is_file():
        return True
    return all((folder / name).is_file() for name in names)


async def _ollama() -> tuple[bool, list[dict]]:
    from .brain import OLLAMA

    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=4)) as http:
            async with http.get(f"{OLLAMA}/api/tags") as reply:
                return True, [{"name": m["name"], "size": m.get("size", 0)} for m in (await reply.json()).get("models", [])]
    except (aiohttp.ClientError, asyncio.TimeoutError, ValueError, KeyError):
        return False, []


async def shown() -> dict:
    runs, models = await _ollama()
    names = {m["name"] for m in models}
    known = {p.ollama for p in PARTS if p.ollama}
    doing = {name: {k: d[k] for k in ("done", "of", "say", "error")} for name, d in _DOING.items()}
    advice = await asyncio.to_thread(hardware.advice)  # which brain this computer can carry, and which one suits it best
    return {
        "parts": [{"fits": advice.get(p.id, ""), "id": p.id, "group": p.group, "name": p.name, "about": p.about, "size": p.size, "licence": p.licence, "page": p.page, "need": advice[p.id] == "best" if p.id in advice else p.need, "there": there(p, names), "model": p.ollama} for p in PARTS],
        "others": [m for m in models if m["name"] not in known], "ollama": runs, "ollama_program": place.program("ollama") is not None, "doing": doing,
        "computer": hardware.shown(),
        "free": shutil.disk_usage(place.DATA if place.DATA.exists() else Path.home()).free,
    }


def begin(what: str) -> None:
    """Fetch a part of the list, or any model of Ollama by its name. Goes on when the page is closed."""
    part = _BY.get(what)
    if part is None and not _NAME.fullmatch(what):
        raise ToolError("That is not the name of a model")
    if (now := _DOING.get(what)) and not now["task"].done():
        return
    if part and shutil.disk_usage(place.DATA if place.DATA.exists() else Path.home()).free < part.size * 1.6 + 1_000_000_000:
        raise ToolError("There is not enough room on the disk for this")
    state: dict[str, Any] = {"done": 0, "of": part.size if part else 0, "say": "Asking for it", "error": ""}
    state["task"] = asyncio.create_task(_work(part or Part(what, "brain", what, "", 0, "", "", ollama=what), state))
    _DOING[what] = state


def stop(what: str) -> None:
    if state := _DOING.pop(what, None):
        state["task"].cancel()


async def _work(part: Part, state: dict) -> None:
    try:
        if part.ollama:
            await _pull(part.ollama, state)
        elif part.id == "library":
            from . import library

            def say(line: str) -> None:
                state["say"] = line
                if found := re.match(r"000-(\d+): [\d,]+ models", line):
                    state["done"] = int(part.size * (int(found[1]) + 1) / 160)

            await asyncio.to_thread(library.build, say)
        else:
            await _files(part, state)
        state.update(say="Ready", done=max(state["of"], 1), of=max(state["of"], 1))
    except asyncio.CancelledError:
        raise
    except (ToolError, aiohttp.ClientError, asyncio.TimeoutError, OSError, ValueError, tarfile.TarError, zipfile.BadZipFile) as exc:
        state["error"] = str(exc) or "The line was cut. Press again: what is there already is not fetched twice"


async def _pull(name: str, state: dict) -> None:
    from .brain import OLLAMA

    if not (await _ollama())[0]:
        raise ToolError("Ollama does not run. Install it from https://ollama.com/download, start it, and press again")
    layers: dict[str, tuple[int, int]] = {}
    async with aiohttp.ClientSession(timeout=_TIME) as http:
        async with http.post(f"{OLLAMA}/api/pull", json={"model": name}) as reply:
            async for raw in reply.content:
                if not raw.strip():
                    continue
                told = json.loads(raw)
                if told.get("error"):
                    raise ToolError(f"Ollama: {told['error']}"[:200])
                if told.get("total"):
                    layers[told.get("digest", "")] = (told.get("completed", 0), told["total"])
                    state["done"], state["of"] = (sum(x[i] for x in layers.values()) for i in (0, 1))
                state["say"] = "Fetching" if told.get("total") else str(told.get("status", ""))[:60]


async def _fetch(http: aiohttp.ClientSession, address: str, target: Path, state: dict, before: int) -> int:
    """One file. What came the last time before the line was cut is kept and gone on with."""
    target.parent.mkdir(parents=True, exist_ok=True)
    part = target.with_name(target.name + ".part")
    have = part.stat().st_size if part.exists() else 0
    async with http.get(address, headers={"Range": f"bytes={have}-"} if have else {}) as reply:
        if reply.status == 416:
            part.unlink(missing_ok=True)
            raise ToolError("The file had changed. Press again")
        if reply.status not in (200, 206):
            raise ToolError(f"{reply.url.host} answered with error {reply.status}")
        if reply.status == 200:
            have = 0
        whole = have + (reply.content_length or 0)
        with part.open("ab" if have else "wb") as out:
            async for piece in reply.content.iter_chunked(1 << 20):
                await asyncio.to_thread(out.write, piece)
                have += len(piece)
                state["done"] = before + have
    if reply.content_length and have != whole:
        raise ToolError("The line was cut. Press again: what is there already is not fetched twice")
    os.replace(part, target)
    return have


async def _files(part: Part, state: dict) -> None:
    folder = MODELS / part.folder
    state["say"] = "Fetching"
    async with aiohttp.ClientSession(timeout=_TIME, headers={"User-Agent": "Jinn (https://github.com/Saif-3/jinn)"}) as http:
        if part.archive and not (part.program and (folder / part.program).is_file()):
            packed = MODELS / f"{part.id}{''.join(Path(part.archive).suffixes[-2:]) if part.archive.endswith('.bz2') else Path(part.archive).suffix}"
            await _fetch(http, part.archive, packed, state, 0)
            state["say"] = "Unpacking"
            await asyncio.to_thread(unpack, packed, folder)
            packed.unlink(missing_ok=True)
        done = 0
        for name, address in part.files.items():
            if (folder / name).is_file():
                done += (folder / name).stat().st_size
                continue
            done += await _fetch(http, address, folder / name, state, done)
    if not there(part, set()):
        raise ToolError("What came was not complete. Press again")


def unpack(packed: Path, folder: Path) -> None:
    """Only plain files, each under its last name: nothing in an archive can choose another place."""
    folder.mkdir(parents=True, exist_ok=True)
    if packed.suffix == ".zip":
        with zipfile.ZipFile(packed) as box:
            for one in box.infolist():
                name = Path(one.filename).name
                if one.is_dir() or not name or name.startswith(".") or re.search(r"(?i)input\d?\.|onepiece|readme", name):
                    continue
                draft = folder / f"{name}.part"
                with box.open(one) as source, draft.open("wb") as out:
                    shutil.copyfileobj(source, out, 1 << 20)
                if not place.WINDOWS:
                    draft.chmod(0o755)
                os.replace(draft, folder / name)
        return
    with tarfile.open(packed) as box:
        for one in box:
            name = Path(one.name).name
            if not one.isfile() or not name or name.startswith(".") or "test_wavs" in one.name:
                continue
            draft = folder / f"{name}.part"
            with box.extractfile(one) as source, draft.open("wb") as out:  # type: ignore[union-attr]
                shutil.copyfileobj(source, out, 1 << 20)
            os.replace(draft, folder / name)


async def remove(what: str) -> None:
    """Give the room on the disk back. Only for models of Ollama and what this list can fetch again."""
    from .brain import OLLAMA

    part = _BY.get(what)
    name = part.ollama if part else what
    if name.startswith("jinn-"):
        raise ToolError("This is Jinn's own brain, trained on this computer. It cannot be fetched again, so it stays")
    if name:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30)) as http:
            async with http.delete(f"{OLLAMA}/api/delete", json={"model": name}) as reply:
                if reply.status != 200:
                    raise ToolError("Ollama did not remove it")
        return
    if part is None:
        raise ToolError("There is no such part")
    if part.id == "library":
        from .library import INDEX

        INDEX.unlink(missing_ok=True)
        return
    names = list(part.files) if part.files and not part.archive else [p.name for p in (MODELS / part.folder).glob("*") if p.is_file() and p.name != "smart-turn.onnx"]
    for one in names:
        (MODELS / part.folder / one).unlink(missing_ok=True)


async def _check() -> None:
    """By hand: python -m jinn.store --check   asks every address whether the file is still there."""
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=40)) as http:
        for part in PARTS:
            total = 0
            for name, address in ({"archive": part.archive} if part.archive else part.files).items():
                async with http.get(address, headers={"Range": "bytes=0-0"}) as reply:
                    size = int((reply.headers.get("Content-Range") or "/0").split("/")[-1])
                    total += size
                    if reply.status not in (200, 206):
                        print("  MISSING", reply.status, name, address)
            if part.files or part.archive:
                print(part.id, f"{total:,}", "listed", f"{part.size:,}", time.strftime("%H:%M:%S"), flush=True)


if __name__ == "__main__":
    asyncio.run(_check())
