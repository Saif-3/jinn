# The tunnel to Claude

When Jinn is stuck on a question, Claude can give an idea. It costs nothing beside the Claude plan you already have, and needs no key.

```
Jinn: "I could not settle this"  →  card in the Mind  →  Claude reads it, lays an idea beside it
                                                             ↓
Jinn learns it  ←  you write what is right, in your own words
```

**Connect:** Settings, Your AI, *Claude as a friend*, **Connect**. This adds one entry to the settings file of the Claude desktop app and keeps a copy of the old file. Quit the Claude app completely and start it again. Then say there: *"Help Jinn with its questions."*

**Without the app:** press **Ask Claude** on a card. The question is copied and Claude opens in your browser; paste it.

**What Claude may do here:** three things (`src/jinn/tunnel.py`).

| Tool | |
|---|---|
| `stuck_questions` | read up to 12 open cards, with what the brains answered |
| `leave_idea` | lay a text on one card |
| `ask_saif` | lay down a new question worth judging |

It sees no files, no screen, no memory and no settings. A card with one of your own wishes is shown only after you pressed **Ask Claude** on it.

**What is learned:** only your words. The idea is kept on the card and never enters notes, rules or training. A test checks this (`tests/test_jinn_beta10.py`).
