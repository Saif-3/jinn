"""The windows inside Jinn: they never lie over each other, and his words move the one he means."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from jinn import brain, desk, onscreen, panes, self as own
from jinn.tools import Files, ToolError

UI = Path(__file__).parents[1] / "src/jinn/ui"


def _stands(*kinds, dock=(), small=False):
    names = {"web": "Speed test", "folder": "Downloads", "code": "Edith", "terminal": "Terminal", "report": "Manual", "file": "paper.pdf", "tree": "Ideas"}
    onscreen.told({"small": small, "open": [{"kind": k, "name": names.get(k, k)} for k in kinds], "kept": [{"kind": k, "name": names.get(k, k)} for k in dock]})


@pytest.fixture(autouse=True)
def _clean():
    yield
    onscreen.told({"small": None, "open": [], "kept": []})
    own.INSIDE.update(small=None, open=[])


@pytest.mark.parametrize(("said", "do", "kind"), [
    ("web টা বামে সরাও", "left", "web"), ("web ta bame sorao", "left", "web"), ("Move the web to the left", "left", "web"), ("ওয়েব পেজটা সামনে আনো", "front", "web"), ("terminal ta samne ano", "front", "terminal"),
    ("Bring the terminal to the front", "front", "terminal"), ("ফোল্ডারটা ডানে রাখো", "right", "folder"), ("downloads ta dan pashe niye jao", "right", "folder"), ("put the folder on the right side", "right", "folder"),
    ("ওয়েবটা সরাও", "down", "web"), ("browser ta soriye dao", "down", "web"), ("hide the terminal", "down", "terminal"), ("terminal ta bondho koro", "close", "terminal"), ("ওয়েব উইন্ডোটা বন্ধ করো", "close", "web"),
    ("Edith er window ta samne ano", "front", "code"), ("এডিথের উইন্ডোটা বড় করো", "large", "code"), ("make the web window bigger", "large", "web"), ("make the terminal smaller", "small", "terminal"),
    ("jinn er screen theke sob window soriye dao", "all down", ""), ("জিনের স্ক্রিন থেকে সব উইন্ডো সরিয়ে দাও", "all down", ""), ("সামনের থেকে সব উইন্ডোগুলো সরাও", "all down", ""), ("সব উইন্ডো বন্ধ করো", "all closed", ""), ("close all windows", "all closed", ""),
    ("minimize everything", "all down", ""), ("bring them all back", "all up", ""), ("সব উইন্ডো ফিরিয়ে আনো", "all up", ""), ("window gula sajiye rakho", "tidy", ""), ("উইন্ডোগুলো পাশাপাশি সাজাও", "tidy", ""), ("tidy up the windows", "tidy", ""),
    ("arrange all windows side by side", "tidy", ""), ("এই উইন্ডোটা বামে নাও", "left", ""), ("move this window to the right", "right", ""), ("Close the Jinn window", "close", ""), ("Make the Jinn window large", "large", ""),
    ("web chara sob soriye dao", "only", "web"), ("ওয়েব বাদে সব বন্ধ করো", "only closed", "web"), ("close everything except the web", "only closed", "web"), ("only keep the terminal", "only", "terminal"),
    ("web bame rakho ar folder dane rakho", "left; right", "web; folder"), ("ওয়েব বামে আর টার্মিনাল ডানে রাখো", "left; right", "web; terminal"), ("put the web on the left and the folder on the right", "left; right", "web; folder"),
    ("web ar folder pashapashi rakho", "left; right", "web; folder"), ("ওয়েব আর ফোল্ডার সরাও", "down; down", "web; folder"), ("Speed test ta samne ano", "front", "web"), ("terminal ta upore rakho", "top", "terminal"), ("টার্মিনাল নিচে নামাও", "bottom", "terminal"),
])  # fmt: skip
def test_what_he_says_of_a_window_is_understood(said, do, kind):
    _stands("web", "folder", "code", "terminal")
    assert panes.match(said) is not None, said
    tool, values, _ = panes.match(said)
    assert (tool, values["do"], values["window"]) == ("windows_inside", do, kind)
    result = panes.windows_inside(Files(), **values)
    assert result.ok and panes.say(result, True) and panes.say(result, False)


@pytest.mark.parametrize("said", [
    "web e bangladesh er news khojo", "open the web", "folder ta kholo", "Downloads folder ta delete koro", "ফাইলটা Documents-এ সরাও", "move the file to Documents", "Close Konsole", "Close Brave on my desktop", "ডেস্কটপের সব উইন্ডো মিনিমাইজ করো",
    "সব ফাইল সরাও", "সব ঠিক আছে?", "write a report about the left wing", "আলো বন্ধ করো", "বামে কী আছে?", "gaan bondho koro", "make a small website", "সব মনে রেখো", "ছোট হও", "turn everything off", "বড় করো", "Close all my programs", "sort all files", "সব কাজ শেষ করো",
    "edit the report and send it", "remove the background of the picture", "clear the bin", "delete the file",
])  # fmt: skip
def test_what_means_something_else_is_left_alone(said):
    _stands("web", "folder", "file", "terminal")
    assert panes.match(said) is None, (said, panes.match(said))


def test_only_where_the_window_is():
    _stands("web")
    assert panes.match("terminal ta samne ano") is None  # it is not there: another place opens it
    _stands("web", dock=["terminal"])
    assert panes.match("terminal ta samne ano")[1] == {"do": "front", "window": "terminal"}
    _stands("web", small=True)
    assert panes.match("web ta bame sorao") is None  # Jinn is only the bar: he means his desktop
    with pytest.raises(ToolError, match="small bar"):
        panes.windows_inside(Files(), "left", "web")
    _stands("web")
    with pytest.raises(ToolError, match="not open inside Jinn. There are: the web"):
        panes.windows_inside(Files(), "left", "terminal")
    with pytest.raises(ToolError, match="not one of"):
        panes.windows_inside(Files(), "explode", "web")


def test_done_is_said_only_after_it_was_seen():
    at = lambda *w, over=False: onscreen.told({"small": False, "open": [{"kind": k, "name": k} for k, *_ in w], "kept": [], "windows": [dict(zip(("kind", "x", "y", "w", "h"), one, strict=True)) for one in w], "over": over})  # noqa: E731
    left = [{"do": "left", "of": "web"}]
    at(("web", 0, 0, 49, 100), ("folder", 51, 0, 49, 100))
    assert panes.stand(left) and not panes.stand([{"do": "right", "of": "web"}]) and panes.stand([{"do": "front", "of": "web"}]) and not panes.stand([{"do": "front", "of": "folder"}])
    assert not panes.stand([{"do": "all down", "of": ""}]) and not panes.stand([{"do": "close", "of": "web"}]) and not panes.stand([{"do": "only", "of": "web"}])
    at(("web", 0, 0, 49, 100), ("folder", 30, 0, 49, 100), over=True)
    assert not panes.stand(left)  # two of them over each other is never done
    at(("web", 0, 0, 100, 100))
    assert panes.stand([{"do": "only", "of": "web"}]) and panes.stand([{"do": "down", "of": "folder"}])
    onscreen.told({"small": False, "open": [], "kept": [{"kind": "web", "name": "Web"}]})
    assert panes.stand([{"do": "all down", "of": ""}]) and not panes.stand([{"do": "all closed", "of": ""}])


def test_a_window_of_jinn_is_not_looked_for_on_the_desktop():
    _stands("web", "folder")
    assert desk._inside("close", "Jinn")(Files()).show == {"windows": [{"do": "close", "of": ""}]}
    assert desk._inside("minimise", "all")(Files()).show == {"windows": [{"do": "all down", "of": ""}]}
    assert desk._inside("minimise", "Jinn")(Files()).show["visit"] == "away"
    assert desk._inside("left", "folder")(Files()).show == {"windows": [{"do": "left", "of": "folder"}]}
    assert desk._inside("close", "Konsole") is None and desk._inside("close", "Brave") is None
    _stands()
    assert desk._inside("maximise", "Jinn")(Files()).show["visit"] == "home" and desk._inside("minimise", "all") is None


def test_looking_at_the_windows_is_not_called_done():
    from jinn.tools import Result

    call = brain.Call("window_control", {"action": "list"})
    assert brain._said_ready(call, True, Result("Brave: x", "Brave", "Open windows", ["Brave: x"])) == ""
    assert brain._said_ready(call, True, Result("x", "x", "Window", ["Brave"])) == "হয়ে গেছে।"


@pytest.mark.skipif(not shutil.which("node"), reason="needs node")
def test_no_two_windows_ever_share_a_place():
    """The sums of ui/panes.js, on three screens, with one to nine windows, hundreds of random moves."""
    code = f"""
      global.window = global; global.addEventListener = () => {{}}; global.document = {{ querySelector: () => null }};
      require({json.dumps(str(UI / "panes.js"))});
      const M = window.jinn.paneMath, bad = [], none = [];
      let seed = 7; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
      for (const [w, h] of [[1268, 640], [1420, 716], [1800, 960]]) {{
        const room = {{ x: 98, y: 18, w, h }};
        for (let n = 1; n <= 9; n++) {{
          const all = M.grid(room, Array.from({{ length: n }}, () => 0.85 + rnd() * 0.5)) || [];
          if (!all.length) none.push(n);
          for (const a of all) if (a.x < room.x - 1 || a.y < room.y - 1 || a.x + a.w > room.x + room.w + 1 || a.y + a.h > room.y + room.h + 1) bad.push(["out", w, n]);
          for (let i = 0; i < all.length; i++) for (let j = 0; j < i; j++) if (M.over(all[i], all[j])) bad.push(["over", w, n, i, j]);
        }}
      }}
      console.log(JSON.stringify(bad)), console.log(Math.min(...none, 99));
    """
    done = subprocess.run(["node", "-e", code], capture_output=True, text=True, timeout=30)
    assert done.stdout.split() == ["[]", "5"], done.stdout[:400] + done.stderr[:600]
