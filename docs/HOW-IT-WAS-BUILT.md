# How Jinn was built

In five days, 24 to 28 December 2026, on one laptop: an Intel i3-1215U with 15 GB of memory and no graphics card. Saif decided, tested by using it, and wrote down what was wrong. The code was written with AI: Claude in the later versions, other assistants before. This page keeps the order of things and, above all, what went wrong, because most of the code is there for one of these reasons.

## 1. A hand for the computer (24 to 26 December)

The start was a fork of [Freefall](https://github.com/walidboulanouar/freefall), a program that moves mouse and keyboard on Mac, Windows and Linux. It could act but not talk, and knew no Bangla. A first Bangla voice (tiny-swara) and a store for lessons were added to it. The two did not grow together well, so Jinn got a server and a page of its own.

## 2. Ears and voices (Beta 1 to 5)

- One ear for both languages wrote English words in Bangla sentences wrongly. Now two listen: Parakeet for English, Indic-Flex for Bangla and mixed speech. A third, smaller one is asked when a word is doubtful.
- Coughs were answered. A small model now tells a cough from a word.
- A voice that saved work on a hot laptop sounded hollow. It never goes below six steps any more.
- Numbers, units and signs were spelled out strangely. `say.py` writes every answer the way it is said aloud.

## 3. Brains

- A small model on the laptop is private but slow, a large one online is quick but often full: on 28 December, 5 of 12 plain questions were refused for a moment. So there is an order: instant facts without any model, short commands without any model, then the online brain, its smaller sister, and the local one.
- Whatever touches files, the screen or messages turns the talk private, and the local brain goes on. Code decides this, not a model.
- Models say "done" without having done it. Every claim is checked against what the tools really did.

## 4. The face (Beta 6 and 7)

Paper cards, a city, planes, flat icons and a grid floor were tried and thrown out: "cartoon", "not a country map". What stayed: one quiet cold light, warm colour only for what is his, and every movement with a real cause. An ordinary canvas needed 40 ms for a picture in the window, so `paint.js` draws on the graphics card instead.

## 5. Learning (Beta 8)

- "It has learned" must be measured. There are exams that are never studied, and the marks are shown when they go down, too.
- A note is kept only when a check against its source passes, a rule only when it helps with the next task.
- The one thing that is truly trained is small: the layer that chooses the tool for a sentence. It trains here in minutes, and a new version is taken only when the exam does not get worse.
- Two functions with one name turned every spoken "yes" into "no" for a day. A test now forbids that.

## 6. Hands and a face (Beta 9)

Two hands at once, and telling its owner from a stranger, measured on 1,000 public pairs of pictures. A nod is never a yes.

## 7. A project of its own (Beta 10)

- He tried the whole list of tests by hand, and every note he wrote became work: the cut-off head on the bench, the missing text field for the judge, the switch that did not switch.
- Learning had almost stopped: the laptop was never cool, idle and empty at the same time. Reading public sources with the online brain needs none of the three.
- One layer for the system (`system/`) replaced what was written for KDE only. Then Windows, tried on GitHub's machines.
- From one picture to a body: six free services were tried, two of them take guests. The body comes in one piece, so the bench cuts it itself: pieces grow from far-apart points and meet where the skin bends inwards.

## What was learned

1. Say what is not proven. "The code is there" and "it works on his desk" are two different sentences.
2. Small models need less freedom, not longer instructions.
3. One mistake, one test, at once.
4. The person who uses it finds in an hour what tests do not find in a week.
