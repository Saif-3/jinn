"""The inside of Jinn's visible terminal window: a real shell that both of them use.

Saif types in it like in any terminal, also his password for sudo, which never leaves the window. Jinn sends commands
through a socket that only this user can open, and gets back what they printed and how they ended. Only the standard library,
because the terminal starts it with the system's own Python.
"""

import json
import os
import pty
import re
import select
import shutil
import signal
import socket
import struct
import sys
import termios
import time
import tty

END = re.compile(rb"\x1b\]777;jinn;(\d+)(?:;([^\x07]*))?\x07")
CLEAN = re.compile(r"\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b[\[(][0-9;?]*[ -/]*[@-~]|\x1b[=>]|[\x00-\x08\x0b-\x1f]")


def main(path: str) -> int:
    os.environ.update(PROMPT_COMMAND=r'''printf "\033]777;jinn;%s;%s\007" "$?" "$PWD"''', JINN_TERMINAL="1", HISTCONTROL="ignorespace")
    child, shell = pty.fork()
    if child == 0:
        os.execvp("bash", ["bash", "-i"])  # so that the end of each command can be told; his own .bashrc is read
    if os.path.exists(path):
        os.unlink(path)
    door = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    old = os.umask(0o177)
    door.bind(path)
    os.umask(old)
    door.listen(2)

    def size(*_: object) -> None:
        import fcntl

        columns, rows = shutil.get_terminal_size()
        fcntl.ioctl(shell, termios.TIOCSWINSZ, struct.pack("HHHH", rows, columns, 0, 0))

    signal.signal(signal.SIGWINCH, size)
    size()
    before = termios.tcgetattr(0) if os.isatty(0) else None
    if before:
        tty.setraw(0)
    guest, asked, seen, started, rest, ready = None, "", b"", 0.0, b"", False
    try:
        while True:
            watch = [shell, door, *([0] if before else []), *([guest] if guest else [])]
            try:
                now, _, _ = select.select(watch, [], [], 0.3)
            except InterruptedError:
                continue
            if 0 in now and before:
                typed = os.read(0, 4096)
                if not typed:
                    break
                os.write(shell, typed)
            if door in now:
                other, _ = door.accept()
                if guest:
                    other.sendall(b'{"busy": true}\n')
                    other.close()
                else:
                    guest = other
            if guest and guest in now:
                told = guest.recv(65536)
                if not told:
                    guest.close()
                    guest, asked = None, ""
                else:
                    wish = json.loads(told)
                    if wish.get("run") is not None:
                        asked, seen, started = wish["run"], b"", time.monotonic()
                        for letter in asked:  # he sees it being typed
                            os.write(shell, letter.encode())
                            time.sleep(0.008 if len(asked) < 200 else 0)
                        os.write(shell, b"\n")
                    elif wish.get("stop"):
                        os.write(shell, b"\x03")
            if shell in now:
                try:
                    out = os.read(shell, 65536)
                except OSError:
                    break  # the shell has ended
                if not out:
                    break
                rest += out
                cut = rest.rfind(b"\x1b]777")
                whole, rest = (rest[:cut], rest[cut:]) if cut >= 0 and b"\x07" not in rest[cut:] else (rest, b"")
                ended = END.search(whole)
                os.write(1, END.sub(b"", whole))
                if asked and guest:
                    seen = (seen + whole)[-400_000:]
                    if ended:
                        text = CLEAN.sub("", END.split(seen)[0].decode("utf-8", "replace").replace("\r\n", "\n").replace("\r", "\n"))
                        first, _, body = text.partition("\n")
                        guest.sendall(json.dumps({"code": int(ended[1]), "folder": (ended[2] or b"").decode("utf-8", "replace"), "text": body if asked[:20] in first or len(first) < 300 else text}).encode() + b"\n")
                        guest.close()
                        guest, asked = None, ""
                    elif re.search(rb"(?i)password[^\n]{0,60}:\s*$|\[Y/n\][^\n]*$|\[y/N\][^\n]*$|\(y/n\)[^\n]*$", CLEAN.sub("", whole.decode("utf-8", "replace")).encode()):
                        guest.sendall(json.dumps({"waits": CLEAN.sub("", whole.decode("utf-8", "replace")).strip().splitlines()[-1][-120:]}).encode() + b"\n")
                elif ended and not ready:
                    ready = True
            if asked and guest and time.monotonic() - started > 3600:
                guest.close()
                guest, asked = None, ""
    finally:
        if before:
            termios.tcsetattr(0, termios.TCSADRAIN, before)
        door.close()
        if os.path.exists(path):
            os.unlink(path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
