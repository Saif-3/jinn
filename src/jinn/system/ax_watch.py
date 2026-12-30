"""What he presses in other programs while he shows Jinn how something is done (Linux). One JSON line for each step on stdout.

The desktop tells no program where the mouse is, and it need not: a program says itself which of its buttons, tabs, fields or lines
was just used, because screen readers need to know it. The words that he writes are never read here, only that he wrote, and where.
Nothing is told from a field for a password. Run with the system's Python, which has gi; it ends when its stdin is closed."""

import json
import sys
import threading
import time

import gi

gi.require_version("Atspi", "2.0")
from gi.repository import Atspi, GLib  # noqa: E402

ROLES = {
    "push button": "button", "button": "button", "toggle button": "button", "entry": "field", "text": "field", "combo box": "field", "page tab": "tab", "link": "link", "menu item": "menu", "check menu item": "menu", "radio menu item": "menu", "menu": "menu",
    "check box": "switch", "switch": "switch", "radio button": "switch", "list item": "item", "table cell": "item", "tree item": "item", "icon": "item",
}  # fmt: skip
last: dict = {}


def tell(event) -> None:  # noqa: ANN001
    """What was chosen is looked at a moment later: a tab that is left tells of itself as well."""
    if event.type.endswith("selected") and event.detail1:
        kind, thing, when = event.type, event.source, time.time()
        GLib.timeout_add(110, lambda: write(kind, thing, True, when) and False)
    else:
        write(event.type, event.source, event.detail1, time.time())


def write(kind: str, thing, on, when: float) -> None:  # noqa: ANN001
    try:
        if thing is None or not (on or kind.startswith(("object:text-changed", "window:"))):
            return
        real = thing.get_role_name()
        if "password" in real:
            return
        if kind.endswith("selected") and not thing.get_state_set().contains(Atspi.StateType.SELECTED):
            return  # told of the tab that is left as well
        app = thing.get_application()
        frame = thing
        for _ in range(60):
            if frame is None or frame.get_role_name() in ("frame", "window", "dialog"):
                break
            frame = frame.get_parent()
        title = (frame.get_name() or "") if frame else ""
        name = " ".join((thing.get_name() or thing.get_description() or "").split())[:120]
        if kind.startswith("window:"):
            row = {"do": "window", "name": title or name, "role": "window"}
        else:
            role = ROLES.get(real)
            if role is None:
                return
            typed = kind.startswith("object:text-changed")
            if typed and role != "field":
                return
            if not typed and not name and role != "field":
                return
            box = thing.get_extents(Atspi.CoordType.WINDOW)
            row = {"do": "write" if typed else "press", "name": name, "role": role, "box": [box.x, box.y, box.width, box.height]}
        row |= {"by": kind.rsplit(":", 1)[-1], "app": (app.get_name() if app else "") or "", "pid": app.get_process_id() if app else 0, "title": title[:160], "t": when}
        same = (row["do"], row["name"], row["role"], row["pid"])
        if same == last.get("same") and row["t"] - last["t"] < (60 if row["do"] == "write" else 0.8):
            last["t"] = row["t"]
            return
        last.update(same=same, t=row["t"])
        print(json.dumps(row, ensure_ascii=False), flush=True)
    except Exception:  # noqa: BLE001, S110  (a program that is just ending)
        pass


def main() -> None:
    listener = Atspi.EventListener.new(tell)
    for kind in ("object:state-changed:focused", "object:state-changed:selected", "object:state-changed:checked", "object:state-changed:pressed", "object:text-changed:insert", "window:activate"):
        listener.register(kind)
    loop = GLib.MainLoop()
    threading.Thread(target=lambda: (sys.stdin.read(), loop.quit()), daemon=True).start()
    print(json.dumps({"do": "ready"}), flush=True)
    loop.run()


main()
