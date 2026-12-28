"""Windows keeps the microphone and the camera shut without a word. Jinn has to find out which switch it is, and say it."""

from __future__ import annotations

import sys
import types

import pytest

from jinn.system import senses

HIS = r"SOFTWARE\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\microphone"


class _Key(str):
    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


def _registry(values: dict) -> types.SimpleNamespace:
    def children(path: str) -> list[str]:
        return sorted({p[len(path) + 1 :].split("\\")[0] for (_, p) in values if p.startswith(path + "\\")})

    def open_key(root, path):
        if (root, path) not in values and not any(r == root and p.startswith(path) for r, p in values):
            raise OSError
        return _Key(f"{root}|{path}")

    def query(key, name):
        root, path = key.split("|", 1)
        return values[(root, path)], 1

    return types.SimpleNamespace(
        HKEY_LOCAL_MACHINE="M", HKEY_CURRENT_USER="U", OpenKey=open_key, QueryValueEx=query,
        QueryInfoKey=lambda key: (len(children(key.split("|", 1)[1])), 0, 0), EnumKey=lambda key, i: children(key.split("|", 1)[1])[i],
    )  # fmt: skip


@pytest.mark.parametrize(
    "off, said",
    [
        (None, ""),
        (("M", HIS), "computer"),
        (("U", HIS), "programs"),
        (("U", rf"{HIS}\NonPackaged"), "desktop"),
        (("U", rf"{HIS}\NonPackaged\C:#Users#x#Jinn#venvs#jinn#Scripts#python.exe"), "jinn"),
        (("U", rf"{HIS}\NonPackaged\C:#Games#game.exe"), ""),  # a no for another program is none of Jinn's business
    ],
)
def test_the_switch_that_is_off_is_found(monkeypatch, off, said):
    values = {("M", HIS): "Allow", ("U", HIS): "Allow", ("U", rf"{HIS}\NonPackaged"): "Allow"}
    if off:
        values[off] = "Deny"
    monkeypatch.setitem(sys.modules, "winreg", _registry(values))
    monkeypatch.setattr(senses, "WINDOWS", True)
    assert senses.blocked("microphone") == said
    assert bool(senses.why("microphone")) == bool(said)


def test_a_windows_without_these_switches_blocks_nothing(monkeypatch):
    monkeypatch.setitem(sys.modules, "winreg", _registry({}))
    monkeypatch.setattr(senses, "WINDOWS", True)
    assert senses.blocked("webcam") == ""


@pytest.mark.skipif(sys.platform != "win32", reason="the real registry")
def test_the_real_registry_can_be_read():
    assert senses.blocked("microphone") in ("", "computer", "programs", "desktop", "jinn")


def test_no_helper_opens_a_black_window():
    from jinn.system import machine

    assert machine.quiet(0) == 0x08000000 and machine.quiet(0x4000) == 0x08004000
    assert machine.quiet(0x10) == 0x10 and machine.quiet(0x8) == 0x8  # a console he asked for stays


@pytest.mark.skipif(sys.platform != "win32", reason="only there")
def test_helpers_still_answer_on_windows():
    import subprocess

    assert subprocess.run([sys.executable, "-c", "print('here')"], capture_output=True, text=True).stdout.strip() == "here"


def test_the_camera_program_hears_jinn_while_it_loads_its_libraries():
    """The program is started with an open line to it, as Jinn does; it must come up and hear a word. On Windows it never did."""
    import subprocess
    from pathlib import Path

    import jinn

    code = "import sys,threading,time; sys.path.insert(0, sys.argv[1]); import hand_camera as h; threading.Thread(target=h._listen, daemon=True).start(); import numpy, cv2; print('up', flush=True)\nwhile not h.SHOW[0]: time.sleep(0.05)\nprint('heard', flush=True); time.sleep(30)"
    child = subprocess.Popen([sys.executable, "-c", code, str(Path(jinn.__file__).parent)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    clock = __import__("threading").Timer(40, child.kill)
    clock.start()
    try:
        assert child.stdout.readline().strip() == "up"
        child.stdin.write("show 5\n")
        child.stdin.flush()
        assert child.stdout.readline().strip() == "heard"
        child.stdin.close()  # Jinn is gone: the program must not stay behind
        assert child.wait(10) is not None
    finally:
        clock.cancel()
        child.kill()
