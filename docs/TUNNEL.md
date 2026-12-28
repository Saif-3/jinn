# The two ways to Claude

## Ask Claude, with one press

In the Mind, under a card, **Ask Claude** sends that one question over your own Claude account and lays the answer on the card (`src/jinn/claude_link.py`). The first time it asks you to connect: Claude Code, Anthropic's own program, opens Claude's sign-in page in your browser. Jinn never sees the password or a token. Each press counts towards the limits of your Claude plan. Claude gets the text of the card, no tools and no files, and a card with a password, code or number of that kind is not sent.

It needs [Claude Code](https://code.claude.com/docs/en/setup) on the computer. It is meant for the owner with his own account: [the rules](https://code.claude.com/docs/en/legal-and-compliance).

Claude Duet lives in the cloud and offers no door through which a program like Jinn could hand it a question.

## The tunnel

When Jinn is stuck on a question, Claude can give an idea. It costs nothing beside the Claude plan you already have, and needs no key.

```
Jinn: "I could not settle this"  →  card in the Mind  →  Claude reads it, lays an idea beside it
                                                             ↓
Jinn learns it  ←  you write what is right, in your own words
```

**Connect:** Settings, Your AI, *Claude as a friend*, **Connect**. This adds one entry to the settings file of the Claude desktop app and keeps a copy of the old file. Quit the Claude app completely and start it again. Then say there: *"Help Jinn with its questions."*

**What Claude may do here:** three things (`src/jinn/tunnel.py`).

| Tool | |
|---|---|
| `stuck_questions` | read up to 12 open cards, with what the brains answered |
| `leave_idea` | lay a text on one card |
| `ask_saif` | lay down a new question worth judging |

It sees no files, no screen, no memory and no settings. A card with one of your own wishes is shown only after you pressed **Ask Claude** on it.

**What is learned:** only your words. The idea is kept on the card and never enters notes, rules or training. A test checks this (`tests/test_jinn_beta10.py`).
