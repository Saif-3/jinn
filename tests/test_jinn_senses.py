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
