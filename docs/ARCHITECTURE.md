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
| Server, window, start | `server.py`, `desktop.py`, `start.py`, `web_room.py`, `doctor.py`, `health.py`, `carry.py` (what was learned, taken to another computer), `self.py` (what it knows of itself and this moment), `settings.py` |
| Brains and their order | `brain.py`, `gemini.py`, `online.py`, `net.py` (is the internet there; `ui/netline.js` shows and says it), `chooser.py` (own trained layer), `skills/` (one page of craft for each kind of work), `omni.py`, `goal.py` (a whole task: look, plan, do, examine), `branches.py`, `compare.py`, `brain_exam.py`, `agent_exam.py`, `claude_link.py`, `live.py` (talking with Gemini Live) |
| Commands without a model | `commands.py`, `rooms.py`, `facts.py`, `words.py` (Bangla in Latin letters), `heard.py`, `direct.py`, `reflex.py`, `panes.py` (the windows inside Jinn), `apprentice.py` (what he taught once, for the whole kind of work), `rehearse.py` (his own wishes, practised with the other brains, and the exam with them), `arrange.py`, `setups.py` (arrangements with a name) (several windows laid out and measured, on the desktop and inside), `bar.py` (the small Jinn), `onscreen.py` (what really stands on the screen), `weather.py`, `agenda.py` (alarms and things to do) |
| What it can do | `tools.py` (list, files, safety), `desk.py`, `reach.py`, `quiet.py` (two small browsers that read pages in the background), `browser.py`, `media.py`, `play.py`, `tidy.py`, `page.py`, `program.py`, `fixer.py` (an error, an output or stuck code: looked at, explained, mended step by step), `solutions.py` (the notebook of solved problems from forums, and what helped him), `ways.py` (the way of working that Claude handed on, in `ways.md`), `keep.py` (saving a file, whole or not at all), `craft.py`, `scratch.py` and `ground/` (what it learns to build from nothing: the map of parts and their examinations) (its own programs in Python), `scribe.py` (the code while it is written, for the small window), `console.py`, `tabs.py`, `controls.py` (buttons, fields and tabs by their true names, told by the programs), `mousekeys.py` (all of the mouse, search where he is), `shortcuts.py` (the keys that do things quickly), `windows.py`, `installer.py`, `tooling.py` (any command line tool by its own manual: reads it, installs it, works with it, builds a small one like it), `howto.py` (how anything is installed or done, out of the maker's pages, wikis and forums; every command has to stand on a page that was read), `mcp.py` (connections: programs and services of others that speak the Model Context Protocol), `addons.py` (plugins: pages of know-how in the SKILL.md form), `front.py` and `tutor.py` (the plain window from which all is used: its first page; its chats, projects, the teacher, lessons, and what they showed about him), `profiles.py` (his browser profiles and their open tabs, used before a new tab is made), `again.py` (closing and restarting Jinn itself, never the computer), `never.py` (what he has forbidden for good), `where.py` (where a page or video opens: there where he says, else he is asked and gets choices), `sounds.py` (what makes the sound he hears; the clock for Live, which has none), `n8n.py`, `research.py`, `pictures.py`, `studio.py`, `space.py`, `try_page.py`, `looks.py`, `atwork.py` (work on the screen) |
| Agents that work by themselves | `coder.py` (Edith, whole projects), `lu.py` (LU, in the background), `repair.py` (mends Jinn), `redesign.py` (its design), `mirror.py` (reads its own code and any other) |
| Safety | `guard.py` (what never goes online), `notices.py` |
| Bench | `things.py`, `library.py`, `sculpt.py`, `workbench.py` |
| Ears and voices | `speech/`, `say.py`, `reader.py` (every answer read by the voice of Live while the internet is there) |
| Eyes, hands, face | `eyes.py`, `watch.py`, `hands.py`, `hand_camera.py`, `face.py`, `sight.py`, `icons.py` (buttons that are only a sign, known by their form on this computer; drawings in `icons.json`, made by `scripts/make_icons.js`), `shown.py` |
| Learning | `daybook.py` (every day as a map), `study.py`, `school.py`, `judge.py`, `knowledge.py`, `learning.py`, `memory.py`, `review.py`, `trainset.py`, `tunnel.py`, `journal.py` (its log), `mood.py` (how he feels, out of his own words), `honest.py` (the truth about its work, another way after a failure, the same mistake caught), `deeds.py`, `graph.py` (one net out of everything it knows, and what the outcomes of its tasks teach about it; ideas from Graphify), `insight.py`, `mentor.py` (Claude, asked when Jinn is stuck; off until he turns it on), `verify.py`, `tending.py`, `patterns.py`, `follow.py` |
| `sums.py` | Small sums and percentages at once, without a brain |
| `portrait.py` | The abstract picture of him, painted by Jinn itself out of counted facts; every form has a reason, his taste is kept, older pictures stay for comparison |
| `book.py`, `recipes.md` | The builder's book: how each kind of part is made, how to make another one, what went wrong before; repair and redesign read the recipe that fits before they write |
| `groups.py` | Sorts what he has to do into kinds (time, work, study, home, people, health, money, his own), by his corrections first and by plain words after them |
| `proof.py` | What Live did is kept under his own words and proven without the internet; notes that lay before a good answer; the days, counted |
| `everyday.py` | Plain everyday wishes (sites, screenshot, music, a command, a message, two programs side by side) understood without a brain, and answered out of the result |
| `ready.py`, `ui/ready.js` | The first start: looks at the computer, says and shows one step at a time, does it where it can, and tests voice, ear and brains at the end |
| `teach.py` | He shows it once with the mouse and Jinn can do it: `watch_me` keeps the names of what he presses (never what he types), `do_shown` does it step by step with a look after each, counts what went right, and stops where a step is not there; `mark_screen` puts numbered boxes round everything that can be pressed. `system/ax_watch.py` hears it on Linux, the pointer and `controls.py` on Windows |
| Models to download | `store.py` |
| Linux and Windows | `system/`: `place` (folders), `machine` (memory, heat, opening things), `win_desk`, `win_input`, `uinput`, `door` (server to window) |
| Page | `ui/`: `glass.js` (panes, Orb and eye), `eye.js` (the small ball beside the bar), `city.js` (sky, water, rafts, lanterns), `plans.js` (his tasks by kind), `ready.js` (first start), `small.js` (the pill and its living edge), `card.html` and `card.js` (the lantern over his other programs, class Card in `desktop.py`), `tongue.js` (English or Bangla), `palette.js` (Ctrl+K), `panes.js` (windows side by side), `dock.js`, `tray.js`, `dictate.js` (writing with the voice), `terminal.js`, `coder.js`, `scribe.js` (the code while it is written), `lu.js`, `tree.js`, `agenda.js`, `app.js` (bar, talk, settings), `scene.js` and `dial.js` (Orb), `city.js` (space), `stage.js` (mind), `bench.js`, `rooms.js` (pictures, web), `coach.js` (teacher), `acts.js` (one picture for each act), `paint.js` (draws on the graphics card) |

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

## How a talk through Live goes (Beta 22)

1. `ui/app.js liveFrame` collects sound. Nothing is sent before `/api/voice` says that it is a voice, and before `isOwn` says that it is not Jinn's own, out of the loudspeaker.
2. The page tells Google when he begins (`start`) and when he has finished (`end`); Google does not guess it from a pause. `pauseFor` decides how long he may be silent: after a whole sentence 0.65–0.95 s, after “the Downloads folder…” 2.3 s, after “and…” 2.7 s.
3. `live.py _talk` lays the line anew when it breaks. The new line gets everything said up to that moment (`_before`), and the page hands a sentence without an answer over once more (`mine.waits`).
4. A wish goes to the same brain as typed words. It goes on while he speaks; what came of it is told afterwards (`after`). His yes or no is read out of what Live heard (`settle`).
5. While the talk is open nothing is studied (`live.STATE["open"]`, `study.TALKING`).

## How a button is pressed

`reach.click` asks the window he works in first: `controls.press` lets the program press its own button and reads afterwards whether something changed. Without names it reads the picture of that window, and only then the whole screen. A message whose end is unknown is not sent twice (`honest.Once`).
