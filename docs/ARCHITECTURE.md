# Which file does what

```
 microphone ─► ears ─► words ─► short command? ──────────────► tool ─► result ─► voice, page
                         │            no                         ▲
                         └─► own layer picks tools ─► a brain ───┘
                                                     NVIDIA, Gemini (public things)
                                                     Ollama on this computer (private things)
```

`python -m jinn` (`start.py`) starts three programs: the server, Ollama if it is there, and the window. The page talks to the server over `127.0.0.1:8786`. Answers come as lines of JSON while they are made.

| Part | Files in `src/jinn` |
|---|---|
| Server, window, start | `server.py`, `desktop.py`, `start.py`, `web_room.py`, `doctor.py` |
| Brains and their order | `brain.py`, `gemini.py`, `online.py`, `chooser.py` (own trained layer), `skills/` (one page of craft for each kind of work) |
| Commands without a model | `commands.py`, `rooms.py`, `facts.py`, `words.py` (Bangla in Latin letters), `heard.py` |
| What it can do | `tools.py` (list, files, safety), `desk.py`, `reach.py`, `browser.py`, `media.py`, `play.py`, `tidy.py`, `page.py`, `program.py` |
| Bench | `things.py`, `library.py`, `sculpt.py`, `workbench.py` |
| Ears and voices | `speech/`, `say.py` |
| Eyes, hands, face | `eyes.py`, `watch.py`, `hands.py`, `hand_camera.py`, `face.py` |
| Learning | `study.py`, `school.py`, `judge.py`, `knowledge.py`, `learning.py`, `memory.py`, `review.py`, `trainset.py`, `tunnel.py` |
| Models to download | `store.py` |
| Linux and Windows | `system/`: `place` (folders), `machine` (memory, heat, opening things), `win_desk`, `win_input`, `uinput`, `door` (server to window) |
| Page | `ui/`: `app.js` (bar, talk, settings), `scene.js` and `dial.js` (Orb), `city.js` (space), `stage.js` (mind), `bench.js`, `rooms.js` (pictures, web), `coach.js` (teacher), `acts.js` (one picture for each act), `paint.js` (draws on the graphics card) |

## Adding a tool

1. Write an async function that returns a `Result`: what the brain may read, what an online brain may read, a title, and `show` for the page.
2. Add a `Tool(name, about, inputs, function, label)`. Tools that change something outside get `confirm`.
3. Draw one act for it in `ui/acts.js`. A test fails without it.
4. If it touches something private, set `read_locally=True`.

## Where data lies

| | Linux | Windows |
|---|---|---|
| Models, notes, memory, settings | `~/.local/share/jinn` | `%LOCALAPPDATA%\Jinn` |
| Keys | `~/.config/jinn`, `~/.config/nvidia` | `%APPDATA%\Jinn` |
