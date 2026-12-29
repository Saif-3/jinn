"""Work that he sees or hears must not run on the slow cores. For Windows; on Linux nothing is needed."""

import sys


def full_speed(first: bool = False) -> None:
    """Windows 11 puts a program without a window on the slow, saving cores after a second or two. That is what he saw on
    29 Dec 2026: the camera ran for a moment, then it jerked and stuck. Here it is told that this work must not wait."""
    if sys.platform != "win32":
        return
    import ctypes

    class Throttling(ctypes.Structure):
        _fields_ = [("version", ctypes.c_ulong), ("control", ctypes.c_ulong), ("state", ctypes.c_ulong)]

    kernel = ctypes.windll.kernel32
    kernel.GetCurrentProcess.restype = ctypes.c_void_p
    kernel.SetProcessInformation.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_ulong]
    kernel.SetPriorityClass.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
    me, wish = kernel.GetCurrentProcess(), Throttling(1, 1 | 4, 0)  # neither slower cores nor coarser clocks
    try:
        kernel.SetProcessInformation(me, 4, ctypes.byref(wish), ctypes.sizeof(wish))
    except AttributeError:
        pass  # an older Windows does not do that
    if first:
        kernel.SetPriorityClass(me, 0x00008000)  # a little above normal
    ctypes.windll.winmm.timeBeginPeriod(1)
