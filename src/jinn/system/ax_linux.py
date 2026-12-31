"""What the programs on the desktop tell about their own buttons, fields and tabs, by name (AT-SPI, made for screen readers).

Run with the system's Python, which has gi. One JSON wish on stdin, one JSON answer on stdout. Nothing here guesses."""

import hashlib
import json
import sys
import time

import gi

gi.require_version("Atspi", "2.0")
from gi.repository import Atspi  # noqa: E402

ROLES = {
    "push button": "button", "button": "button", "toggle button": "button", "entry": "field", "text": "field", "password text": "password", "combo box": "field", "page tab": "tab", "link": "link", "menu item": "menu", "check menu item": "menu", "radio menu item": "menu", "menu": "menu",
    "check box": "switch", "switch": "switch", "radio button": "switch", "slider": "slider", "list item": "item", "table cell": "item", "tree item": "item", "document web": "page", "spin button": "field", "icon": "item", "heading": "heading",
}  # fmt: skip
WINDOW = Atspi.CoordType.WINDOW


def frames(pids: list, title: str) -> list:
    desk, found = Atspi.get_desktop(0), []
    for i in range(desk.get_child_count()):
        app = desk.get_child_at_index(i)
        if app is None:
            continue
        try:
            mine = app.get_process_id() in pids
            for k in range(app.get_child_count()):
                frame = app.get_child_at_index(k)
                if frame is None:
                    continue
                name = frame.get_name() or ""
                near = bool(title) and (name == title or name.split(" - ")[0] == title.split(" - ")[0])
                if mine or near:
                    found.append((mine * 1 + near * 2 + frame.get_state_set().contains(Atspi.StateType.ACTIVE) * 1, frame))
        except Exception:  # noqa: BLE001  (a program that is just ending)
            continue
    return [f for _, f in sorted(found, key=lambda x: -x[0])]


def walk(frame, most: int = 9000, seconds: float = 4.0):  # noqa: ANN001, ANN201
    """Everything that can be seen, with the way to it. What is hidden is not gone into."""
    began, todo, n = time.monotonic(), [(frame, ())], 0
    while todo and n < most and time.monotonic() - began < seconds:
        thing, way = todo.pop(0)
        n += 1
        try:
            states = thing.get_state_set()
            if way and not states.contains(Atspi.StateType.SHOWING) and thing.get_role_name() != "page tab":
                continue
            yield thing, way, states
            for k in range(min(400, thing.get_child_count())):
                child = thing.get_child_at_index(k)
                if child is not None:
                    todo.append((child, (*way, k)))
        except Exception:  # noqa: BLE001
            continue


def address_of(thing) -> str:  # noqa: ANN001
    for ask in (lambda: thing.get_document_iface().get_document_attribute_value("DocURL"), lambda: thing.get_document_iface().get_document_attributes().get("DocURL"), lambda: (thing.get_attributes() or {}).get("URL")):
        try:
            if found := ask():
                return str(found)
        except Exception:  # noqa: BLE001, S112
            continue
    return ""


def told(thing, way, states) -> dict | None:  # noqa: ANN001
    role = ROLES.get(thing.get_role_name())
    if not role:
        return None
    name = (thing.get_name() or thing.get_description() or "").strip()
    editable = states.contains(Atspi.StateType.EDITABLE)
    if role == "field" and not editable and thing.get_role_name() == "text":
        return None  # words that are only read
    if not name and role not in ("field", "password", "page"):
        return None
    box = thing.get_extents(WINDOW)
    if box.width < 2 or box.height < 2:
        return None
    one = {"name": name[:160], "role": role, "x": box.x, "y": box.y, "w": box.width, "h": box.height, "way": list(way)}
    if states.contains(Atspi.StateType.SELECTED) or states.contains(Atspi.StateType.CHECKED) or states.contains(Atspi.StateType.PRESSED):
        one["on"] = True
    if states.contains(Atspi.StateType.FOCUSED):
        one["focus"] = True
    if not states.contains(Atspi.StateType.ENABLED) and not states.contains(Atspi.StateType.SENSITIVE):
        one["off"] = True
    if role == "page" and (address := address_of(thing)):
        one["url"] = address[:300]
    return one


_WRITTEN = {"label", "static", "text", "entry", "paragraph", "alert", "notification", "status bar", "statusbar", "info bar", "log", "progress bar", "spin button", "slider", "combo box", "dialog"}


def written_in(thing) -> str:  # noqa: ANN001
    """What is written there now: the display of a calculator, a line that says “sent”. Only to see whether a press changed something."""
    try:
        role = thing.get_role_name()
        if role not in _WRITTEN:
            return ""
        said = thing.get_name() or ""
        if role != "label" and thing.get_text_iface() is not None:
            said += "|" + (thing.get_text(0, min(400, thing.get_character_count())) or "")
        if role in ("progress bar", "slider", "spin button") and thing.get_value_iface() is not None:
            said += f"|{thing.get_current_value()}"
        return said
    except Exception:  # noqa: BLE001
        return ""


def go(frame, way):  # noqa: ANN001, ANN201
    for k in way:
        frame = frame.get_child_at_index(k)
        if frame is None:
            return None
    return frame


def woken() -> bool:
    """The programs of KDE and GNOME tell their names only while somebody listens. True when that had to be said just now."""
    from gi.repository import Gio, GLib

    try:
        bus = Gio.bus_get_sync(Gio.BusType.SESSION)
        ask = lambda how, values, back: bus.call_sync("org.a11y.Bus", "/org/a11y/bus", "org.freedesktop.DBus.Properties", how, values, back, Gio.DBusCallFlags.NONE, 1500)  # noqa: E731
        if ask("Get", GLib.Variant("(ss)", ("org.a11y.Status", "IsEnabled")), GLib.VariantType("(v)")).unpack()[0]:
            return False
        ask("Set", GLib.Variant("(ssv)", ("org.a11y.Status", "IsEnabled", GLib.Variant("b", True))), None)
        return True
    except GLib.Error:
        return False


def main() -> dict:
    wish = json.load(sys.stdin)
    if wish["do"] == "read" and woken():
        time.sleep(0.7)  # they notice it a moment later
    found = frames(wish.get("pids") or [], wish.get("title", ""))
    if not found:
        return {"error": "silent"}  # this program tells nothing about itself
    if wish["do"] == "read":
        for frame in found[:3]:
            rows, mark = [], hashlib.blake2b(digest_size=10)
            for thing, way, states in walk(frame):
                if t := told(thing, way, states):
                    rows.append(t)
                if (t or {}).get("role") != "password" and (said := written_in(thing)):
                    mark.update(said.encode("utf-8", "replace"))
            if rows:
                box = frame.get_extents(WINDOW)
                return {"frame": [box.x, box.y, box.width, box.height], "title": frame.get_name(), "rows": rows[:1500], "written": mark.hexdigest()}
        return {"error": "silent"}
    for frame in found[:3]:
        thing = go(frame, wish["way"])
        if thing is None or (thing.get_name() or thing.get_description() or "").strip()[:160] != wish["name"]:
            same = [(x, t) for x, way, states in walk(frame) if (t := told(x, way, states)) and t["name"] == wish["name"] and t["role"] == wish["role"]]
            if len(same) > 1:  # it moved, and there are several of that name: the wrong one is worse than none
                return {"error": "moved"}
            thing = same[0][0] if same else None
        if thing is None:
            continue
        if wish["do"] == "focus":
            return {"done": bool(thing.grab_focus())}
        if wish["do"] == "write":
            thing.grab_focus()
            took = bool(thing.set_text_contents(wish["text"]))
            try:
                stands = thing.get_text(0, thing.get_character_count())
            except Exception:  # noqa: BLE001
                return {"done": took}
            return {"done": took and stands.strip() == wish["text"].strip(), "stands": stands[:300]}  # what really stands there counts, not that it was taken
        if wish["role"] in ("tab", "item") and (over := thing.get_parent()):  # a tab or a line is chosen in what holds it
            try:
                if over.select_child(thing.get_index_in_parent()) and thing.get_state_set().contains(Atspi.StateType.SELECTED):
                    return {"done": True, "how": "select"}
            except Exception:  # noqa: BLE001, S110  (it offers no choosing: then its own way)
                pass
        many = thing.get_n_actions()
        names = [(thing.get_action_name(k) or "").lower() for k in range(many)]
        chosen = next((k for word in ("press", "click", "activate", "jump", "select", "open", "check", "toggle", "do", "") for k, name in enumerate(names) if word in name), None)
        if chosen is None:
            return {"error": "it cannot be pressed this way"}
        try:
            took = bool(thing.do_action(chosen))
        except Exception:  # noqa: BLE001  (a menu or a question that opens keeps the program busy: pressed it is, but nobody says what came of it)
            return {"done": False, "unsure": True, "how": names[chosen]}
        after = {}
        if took and wish["role"] == "switch":
            time.sleep(0.15)
            try:
                states = thing.get_state_set()
                after = {"on": states.contains(Atspi.StateType.CHECKED) or states.contains(Atspi.StateType.PRESSED) or states.contains(Atspi.StateType.SELECTED)}
            except Exception:  # noqa: BLE001, S110  (it is gone after the press, and that is an answer too)
                pass
        return {"done": took, "how": names[chosen], **after}
    return {"error": "gone"}


if __name__ == "__main__":
    try:
        answer = main()
    except Exception as exc:  # noqa: BLE001
        answer = {"error": f"{type(exc).__name__}: {exc}"[:200]}
    print(json.dumps(answer, ensure_ascii=False))
