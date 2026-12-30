# Jinn

A personal assistant that lives on your own computer. You speak Bangla, English or both in one sentence, and it does things: opens and finds files, plays music, looks things up, takes a car apart in 3D, reads the screen when you ask about it, and learns from your corrections.

![Jinn at rest](docs/pictures/home.webp)

**Status: Beta 18, December 2026.** Made for one person and used by him every day on Linux and Windows 11. [What works where](#what-works-where) says plainly what has been tried and what has not.

বাংলায় ইনস্টল করার নিয়ম: [docs/SETUP-WINDOWS.md](docs/SETUP-WINDOWS.md#বাংলায়)

## What it can do

| | |
|---|---|
| ![Folders as things in space](docs/pictures/space.webp) | **Space.** Your folders as bodies you can fly round. Files open inside Jinn, large, with their real first page. Moving, deleting and sending ask first. |
| ![A phone in its parts](docs/pictures/bench.webp) | **Bench.** Say "draw a 3D model of a car" and one of 740,000 open models comes. Pull it apart, turn every part by itself, ask "what is this part?" |
| ![A plane made from one picture](docs/pictures/from-a-picture.webp) | **From a picture.** One photo becomes a body, and the bench cuts it into pieces where it narrows. |
| ![Learning the hand signs](docs/pictures/hands.webp) | **Hands.** Point, click, drag and scroll in the air. A teacher shows you your own hand and says which finger is wrong. |
| ![The mind and the judge](docs/pictures/mind.webp) | **Mind.** Every checked note is a light. What Jinn could not settle waits for your verdict, in your own words. |

Also: a browser inside its own window, your pictures one by one, reading the screen, a small bar that lies over other programs, websites and programs written from one sentence, a face it can tell from a stranger's.

## Install

**Windows 11** (or 10, 64-bit)

1. Press the green **Code** button above, then **Download ZIP**. Unpack it.
2. Double-click **Install on Windows.bat**. It needs no administrator and downloads about 2 GB.
3. Start **Jinn** from the desktop. Go to **Settings, Models and set-up, Get all of them**.

Step by step, with what to do when something goes wrong: [docs/SETUP-WINDOWS.md](docs/SETUP-WINDOWS.md)

**Linux** (made on Arch with KDE Plasma and Wayland)

```bash
git clone https://github.com/Saif-3/jinn && cd jinn
scripts/install.sh
```

Then start Jinn from the application menu, or with `scripts/jinn.sh`.

Is everything in order? `python -m jinn.doctor` tries every part and says what is missing. It presses no key and opens no camera.

**What it needs:** 16 GB of memory for the brain on this computer (8 GB with the lighter one), about 12 GB of disk, no graphics card. A free [NVIDIA](https://build.nvidia.com) or [Gemini](https://aistudio.google.com/apikey) key makes it much quicker and is not required.

## What stays on your computer

- Always here: your messages and mail, banks and payments, passwords, one-time codes, cards, identity papers, health, private windows, what Jinn remembers about you, your voice (unless Live is on) and your face. `guard.py` decides this by the names of windows and files and by the words in them; it can miss something it does not know, so turn the switch off when that would matter.
- Files, commands and the screen may be read by the online brain **when you ask about them** and nothing of the above is in them. That is quick, and it can really see. The switch "Good eyes and quick brains online" under Settings, Screen and hands, turns it off; then the brain on this computer answers all of that, as before. With a free Gemini key Google may use what is sent to improve its products.
- The last 400 recordings of your voice are kept in a private folder on this computer (`voice`), so that the ears can be tested and trained on them later. They are never sent anywhere. Start Jinn with `JINN_KEEP_VOICE=no` and none is kept. Of a face only 128 numbers per look are kept, never a picture.
- **Live** (off until you turn it on) is the exception for your voice: while it is on, what you say goes to Google's Gemini Live, for talking without waiting. What Jinn finds for you is told to Google as well, so that one voice says everything; passwords, codes and the numbers of cards and papers are taken out before.
- The server listens on `127.0.0.1` only.
- Online go: general questions (to NVIDIA or Gemini, if you gave a key), web searches, pages you open, and a picture if you choose "Exactly this one" on the bench. Jinn says so at the place where you choose it.
- Waving a hand or nodding never counts as a yes. Deleting, sending, installing and running commands wait for a word or a press.

More: [SECURITY.md](SECURITY.md)

## How it learns

1. It reads open sources (Python's documentation, Wikipedia, textbooks), writes a note, and keeps the note only when a check against the source passes.
2. The brains question each other. Rules that help with the next task stay, the others are thrown away.
3. What they cannot settle comes to you. Your own words count most.
4. Its small own layer, which picks the right tool for a sentence, is trained again on this computer from open data and your verdicts. It takes the new version only when the same exam goes no worse.
5. When it is stuck it can ask Claude for an idea, through the [tunnel](docs/TUNNEL.md). Jinn learns only what you then say yourself.

It does not become a larger language model by this. It gets better at finding what is known and at knowing what *you* mean.

## What works where

| | Linux (KDE, Wayland) | Windows 11 |
|---|---|---|
| Talk, brains, learning, bench, hands, pictures | used every day | same code; tested by machine only |
| Windows, volume, music, opening programs | used every day | written for Windows; tested by machine only |
| Mouse and keyboard | used every day | written, not yet tried by a person |
| Running programs it wrote | locked in with bubblewrap | no lock there, so it asks every time |
| Other Linux desktops | windows cannot be moved | |

## For developers

```bash
uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python -r requirements/linux.txt pytest ruff
.venv/bin/python -m pytest -q tests
```

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): which file does what
- [docs/HOW-IT-WAS-BUILT.md](docs/HOW-IT-WAS-BUILT.md): from the first evening to Beta 10, with what went wrong
- [docs/DESIGN.md](docs/DESIGN.md): how it looks, moves and speaks
- [CHANGELOG.md](CHANGELOG.md)

There is no build step: the page is plain JavaScript, the server plain Python.

## Licence

MIT, see [LICENSE](LICENSE). Jinn began as a fork of [Freefall](https://github.com/walidboulanouar/freefall) and still uses its hands for mouse and keyboard. The models it downloads have licences of their own; the page "Models and set-up" shows them, and [src/jinn/LICENSES](src/jinn/LICENSES) lists what is built in.
