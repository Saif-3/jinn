# Safety

## The rules

- **Local first.** The server binds to `127.0.0.1`, checks the Host and Origin of every request, and accepts changes only from its own page.
- **Sensitive things never go online.** Tools that touch files, the screen or messages mark their results as private; then the local brain answers. Since 28 December 2026 such a result may go to an online brain when the owner allows it (setting `share`) and `guard.py` finds nothing sensitive: no bank, password, code, card, identity number, key, chat, mail or private window. This is decided in code, not by a model. A picture of the screen leaves only after its words were read here and passed the same check; when they cannot be read, it stays.
- **What it reads is data.** Text from web pages, files and the screen cannot give orders. It is marked as data, and tools with consequences ask you, whoever asked for them.
- **You confirm** deleting, moving many things, sending, installing, running commands, and pressing buttons that buy, send or delete. Hands and nods never count as a yes.
- **Off limits:** key stores, browser profiles, `.ssh`, password managers, banks. The eyes do not read such windows, and the hands do not type into password fields.
- **Programs it wrote** run without internet inside bubblewrap on Linux. Windows has no such lock, so it asks before every run.
- **Your Claude account** is signed in by Claude Code on Claude's own page. Jinn starts that program without tools, files and settings, for one question per press, and reads only whether you are signed in.
- **Keys** lie in one file that only you can read. They are never logged, shown or sent anywhere but to their own service.
- **CAPTCHAs** are left to you.

## Known limits

- Face recognition is politeness, not a lock: a good photo can fool it.
- On Windows any program of the same user can talk to a program on `127.0.0.1`, as with every local tool.
- `guard.py` knows patterns, not meaning. A secret written in plain words ("my cat's name opens the safe") is not recognised.
- A brain can be wrong. That is why the list above is code.

## Found something?

Open a private security advisory on the project's page (Security, Report a vulnerability). Please do not put keys or personal files into an issue.
