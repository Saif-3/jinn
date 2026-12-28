"""A free picture from the internet into one of his folders. Openverse lists pictures that their
makers have released (Creative Commons and public domain); adult ones are left out by it."""

from __future__ import annotations

import asyncio
import re
from pathlib import Path

import aiohttp

from .tools import TOOLS, Files, Result, Tool, ToolError

_FIND = "https://api.openverse.org/v1/images/"
_ENDS = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp", "image/gif": ".gif"}
_MOST = 25_000_000
_found: dict[str, dict] = {}  # what he was asked about is what is then downloaded


async def _choose(about: str) -> dict:
    about = " ".join(re.sub(r"(?i)\b(?:any|some|an?|the|image|picture|photo|pic)s?\b", " ", about).split()) or "nature landscape"
    if about in _found:
        return _found[about]
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=25), headers={"User-Agent": "Jinn personal assistant"}) as http:
            async with http.get(_FIND, params={"q": about, "page_size": 20, "mature": "false"}) as reply:
                if reply.status != 200:
                    raise ToolError(f"The picture library does not answer (error {reply.status})")
                rows = (await reply.json()).get("results", [])
    except (aiohttp.ClientError, asyncio.TimeoutError) as exc:
        raise ToolError(f"The picture library cannot be reached ({type(exc).__name__})") from None
    good = [r for r in rows if str(r.get("url", "")).startswith("https://")]
    if not good:
        raise ToolError(f"There is no free picture of “{about}”")
    best = next((r for r in good if (r.get("width") or 0) >= 1100 and (r.get("height") or 0) >= 700), good[0])
    _found[about] = best
    while len(_found) > 20:
        _found.pop(next(iter(_found)))
    return best


def _where(files: Files, folder: str) -> Path:
    path = files.path(folder or "Pictures")
    if not path.is_dir():
        raise ToolError("That is not a folder")
    return path


async def _question(files: Files, about: str = "", folder: str = "Pictures") -> tuple[str, str]:
    one = await _choose(about)
    return "Download this picture?", f"{one.get('title') or 'Without a title'}\nby {one.get('creator') or 'unknown'}, licence {str(one.get('license') or '').upper()} {one.get('license_version') or ''}\nfrom {one.get('source') or one.get('provider')}\n\nInto {files.show(_where(files, folder))}"


async def download_picture(files: Files, about: str = "", folder: str = "Pictures") -> Result:
    one, path = await _choose(about), _where(files, folder)
    body = bytearray()
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=90), headers={"User-Agent": "Jinn personal assistant"}) as http:
            async with http.get(one["url"]) as reply:
                kind = (reply.content_type or "").lower()
                if reply.status != 200 or kind not in _ENDS:
                    raise ToolError("That picture is not there any more. Ask for another one")
                async for part in reply.content.iter_chunked(65536):
                    body += part
                    if len(body) > _MOST:
                        raise ToolError("That picture is too large")
    except (aiohttp.ClientError, asyncio.TimeoutError) as exc:
        raise ToolError(f"The download stopped ({type(exc).__name__})") from None
    name = re.sub(r"[^\w -]+", "", str(one.get("title") or about or "picture")).strip()[:60] or "picture"
    target, n = path / f"{name}{_ENDS[kind]}", 1
    while target.exists():
        n += 1
        target = path / f"{name} ({n}){_ENDS[kind]}"
    await asyncio.to_thread(target.write_bytes, bytes(body))
    inside = path.relative_to(files.home).as_posix() if files.home in path.parents else ""
    said = f"Downloaded “{name}” by {one.get('creator') or 'unknown'} ({str(one.get('license') or '').upper()}), {len(body) / 1e6:.1f} MB, to {files.show(target)} [{files.handle(target)}]"
    return Result(said, said, "Downloaded", [files.show(target)], show={"folder": inside} if inside else None)


TOOLS["download_picture"] = Tool("download_picture", "Find a free picture on the internet and save it in one of his folders. Use this whenever he wants an image or photo downloaded and gives no address", {"about": "what is on it, for example mountain lake (optional: anything nice)", "folder": "where to, for example Pictures (optional: Pictures)"}, download_picture, "Downloading a picture", _question)
