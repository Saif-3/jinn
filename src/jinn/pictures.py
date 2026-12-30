"""A picture from the internet into one of his folders: from the web, read in the background with Obscura, from
Wikimedia Commons, or from Openverse. Adult ones are left out by all three."""

from __future__ import annotations

import asyncio
import base64
import html
import re
from pathlib import Path
from urllib.parse import quote_plus, urlsplit

import aiohttp

from .tools import TOOLS, Files, Result, Tool, ToolError

_FIND = "https://api.openverse.org/v1/images/"
_ENDS = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp", "image/gif": ".gif"}
_MOST = 25_000_000
_AGENT = {"User-Agent": "Jinn personal assistant"}
_found: dict[str, list[dict]] = {}  # what he was asked about is what is then downloaded


def _bare(about: str) -> str:
    return " ".join(re.sub(r"(?i)\b(?:any|some|an?|the|image|picture|photo|pic)s?\b", " ", about).split()) or "nature landscape"


async def _web(about: str) -> list[dict]:
    """From the whole web, read in the background with Obscura, the small browser he gave Jinn. Adult ones are left out by the search."""
    from .reach import OBSCURA

    address = f"https://www.bing.com/images/search?q={quote_plus(about)}&adlt=strict&qft=+filterui:imagesize-large"
    page = ""
    try:  # the quick way first; when the search wants a real browser, Obscura
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=6), headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Jinn personal assistant", "Accept-Language": "en"}) as http:
            async with http.get(address) as reply:
                page = await reply.text(errors="replace") if reply.status == 200 else ""
    except (aiohttp.ClientError, asyncio.TimeoutError):
        pass
    if "murl" not in page and OBSCURA.is_file():
        process = await asyncio.create_subprocess_exec(
            str(OBSCURA), "fetch", address, "--dump", "html", "--quiet", "--timeout", "15",
            stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL,
        )  # fmt: skip
        try:
            data, _ = await asyncio.wait_for(process.communicate(), 22)
        except asyncio.TimeoutError:
            process.kill()
            return []
        page = data.decode("utf-8", "replace")
    page = html.unescape(page)
    rows = []
    for url in dict.fromkeys(re.findall(r'"murl":"(https://[^"\\]+)"', page)):
        if re.search(r"(?i)\.(?:jpe?g|png|webp)(?:$|\?)", url) and not _SHOPS.search(url):
            rows.append({"url": url, "title": about, "creator": urlsplit(url).hostname, "license": "", "source": urlsplit(url).hostname, "own": True})
    return rows[:8]


async def _commons(about: str) -> list[dict]:
    """Wikimedia Commons: free pictures, no key and room for everybody."""
    ask = {"action": "query", "format": "json", "generator": "search", "gsrsearch": f"{about} filetype:bitmap", "gsrnamespace": "6", "gsrlimit": "12", "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata", "iiurlwidth": "1920"}
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=12), headers=_AGENT) as http:
        async with http.get("https://commons.wikimedia.org/w/api.php", params=ask) as reply:
            pages = ((await reply.json(content_type=None)).get("query") or {}).get("pages", {}) if reply.status == 200 else {}
    rows = []
    for one in sorted(pages.values(), key=lambda p: p.get("index", 99)):
        info = (one.get("imageinfo") or [{}])[0]
        if info.get("mime") not in _ENDS or (info.get("width") or 0) < 700:
            continue
        more = info.get("extmetadata") or {}
        maker = re.sub(r"<[^>]+>", "", (more.get("Artist") or {}).get("value", "")).strip()[:60]
        rows.append({"url": info.get("thumburl") or info["url"], "title": re.sub(r"^File:|\.\w+$", "", one["title"]), "creator": maker, "license": (more.get("LicenseShortName") or {}).get("value", ""), "source": "Wikimedia Commons"})
    return rows


async def _openverse(about: str) -> list[dict]:
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=12), headers=_AGENT) as http:
        async with http.get(_FIND, params={"q": about, "page_size": 20, "mature": "false"}) as reply:
            rows = (await reply.json()).get("results", []) if reply.status == 200 else []
    good = [r for r in rows if str(r.get("url", "")).startswith("https://")]
    return sorted(good, key=lambda r: not ((r.get("width") or 0) >= 1100 and (r.get("height") or 0) >= 700))[:6]


async def _choose(about: str) -> list[dict]:
    """Pictures that fit, the best first. Three places are asked: until 28 Dec 2026 it was only Openverse, which has
    room for a few questions an hour, and then Jinn said that the picture service was busy."""
    about = _bare(about)
    if about in _found:
        return _found[about]
    rows: list[dict] = []
    for found in await asyncio.gather(*(place(about) for place in (_web, _commons, _openverse)), return_exceptions=True):
        rows += found if isinstance(found, list) else []
    if not rows:
        raise ToolError(f"No picture of “{about}” was found. Is the internet there?")
    _found[about] = rows
    while len(_found) > 20:
        _found.pop(next(iter(_found)))
    return rows


def _where(files: Files, folder: str) -> Path:
    path = files.path(folder or "Pictures")
    if not path.is_dir():
        raise ToolError("That is not a folder")
    return path


async def _question(files: Files, about: str = "", folder: str = "Pictures") -> tuple[str, str]:
    one = (await _choose(about))[0]
    rights = "It belongs to its maker: for yourself, not to publish." if one.get("own") else f"licence {one.get('license') or 'unknown'}"
    return "Download this picture?", f"{one.get('title') or 'Without a title'}\nfrom {one.get('source') or one.get('provider')}, {rights}\n\nInto {files.show(_where(files, folder))}"


async def _bytes(url: str) -> tuple[bytes, str]:
    """The picture behind an address, and its ending. Addresses inside his own network are not asked."""
    from .reach import _open_download

    if found := re.match(r"data:(image/[\w.+-]+);base64,", url):
        return base64.b64decode(url[found.end() :]), _ENDS.get(found[1], ".jpg")
    body = bytearray()
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=40, sock_connect=8), headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Jinn personal assistant"}) as http:
        async with await _open_download(http, url) as reply:
            kind = (reply.content_type or "").lower()
            if kind not in _ENDS:
                raise ToolError("That is no picture")
            async for part in reply.content.iter_chunked(65536):
                body += part
                if len(body) > _MOST:
                    raise ToolError("That picture is too large")
    return bytes(body), _ENDS[kind]


async def _keep(files: Files, path: Path, title: str, body: bytes, ending: str) -> Path:
    name = re.sub(r"[^\w -]+", "", title).strip()[:60] or "picture"
    target, n = path / f"{name}{ending}", 1
    while target.exists():
        n += 1
        target = path / f"{name} ({n}){ending}"
    from . import keep

    await asyncio.to_thread(keep.save, target, body)
    return target


async def download_picture(files: Files, about: str = "", folder: str = "Pictures") -> Result:
    rows, path = await _choose(about), _where(files, folder)
    for one in rows:  # some sites do not give their pictures away: then the next one
        try:
            body, ending = await _bytes(one["url"])
        except (ToolError, aiohttp.ClientError, asyncio.TimeoutError, ValueError):
            continue
        if len(body) < 30_000:
            continue
        _found.pop(_bare(about), None)  # asked again, he gets another one
        target = await _keep(files, path, str(one.get("title") or about or "picture"), body, ending)
        inside = path.relative_to(files.home).as_posix() if files.home in path.parents else ""
        rights = "it belongs to its maker, so for himself and not to publish" if one.get("own") else f"licence {one.get('license') or 'unknown'}"
        said = f"Downloaded “{target.stem}” from {one.get('source') or 'the web'} ({rights}), {len(body) / 1e6:.1f} MB, to {files.show(target)} [{files.handle(target)}]"
        return Result(said, said, "Downloaded", [files.show(target)], show={"folder": inside} if inside else None)
    raise ToolError("Pictures were found, but none of the sites let me download one. Say it a little differently")


_SHOPS = re.compile(r"(?i)shutterstock|alamy|istock|gettyimages|dreamstime|depositphotos|123rf|adobe|freepik|vecteezy|stock")  # small, and with their name across the picture
_ON_PAGE = """(() => [...document.images].map((i) => { const r = i.getBoundingClientRect(); return { u: i.currentSrc || i.src, w: r.width, h: r.height, x: r.x, y: r.y, t: i.alt || "" }; })
  .filter((i) => i.w >= 90 && i.h >= 70 && i.y + i.h > 0 && i.y < innerHeight && /^(https?:|data:image)/.test(i.u) && !/logo|avatar|sprite|favicon/i.test(i.u.slice(0, 200)))
  .sort((a, b) => Math.round(a.y / 60) - Math.round(b.y / 60) || a.x - b.x).slice(0, 30))()"""
_NTH = {"first": 0, "1": 0, "second": 1, "2": 1, "third": 2, "3": 2, "fourth": 3, "4": 3, "fifth": 4, "5": 4, "last": -1}


async def save_picture_on_page(files: Files, which: str = "first") -> Result:
    """The picture that he sees on the web page inside Jinn."""
    from .browser import BROWSER

    if not BROWSER.is_open:
        raise ToolError("No page is open in Jinn's browser. Search for pictures there first")
    seen = await BROWSER.run(_ON_PAGE) or []
    at = _NTH.get(re.sub(r"(?<=\d)(?:st|nd|rd|th)$", "", which.strip().lower()), 0)
    if not seen or at >= len(seen):
        raise ToolError("There is no such picture on the page now")
    one = seen[at]
    try:
        body, ending = await _bytes(one["u"])
    except (aiohttp.ClientError, asyncio.TimeoutError, ValueError):
        raise ToolError("The site did not give that picture") from None
    target = await _keep(files, _where(files, "Downloads"), one["t"] or "picture", body, ending)
    said = f"Saved the {which} picture of the page to {files.show(target)} [{files.handle(target)}]"
    return Result(said, said, "Downloaded", [files.show(target)], show={"folder": "Downloads"})


TOOLS["save_picture_on_page"] = Tool("save_picture_on_page", "Save a picture that he sees now on the web page in Jinn's browser to Downloads: “download the first image”", {"which": "first, second, third … or last"}, save_picture_on_page, "Saving the picture")
TOOLS["download_picture"] = Tool("download_picture", "Find a picture on the internet and save it in one of his folders. Use this whenever he wants an image or photo downloaded and gives no address", {"about": "what is on it, for example mountain lake (optional: anything nice)", "folder": "where to, for example Pictures (optional: Pictures)"}, download_picture, "Downloading a picture", _question)
