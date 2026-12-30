# Jinn design

How it is made, piece by piece, and how a new piece is added: `src/jinn/skills/8-own-design.md`. Jinn reads that page itself, and changes its own design with `redesign.py` when Saif asks.

One place for every decision about how Jinn looks, moves and speaks. Change the design here first, then in the code. The files are in `src/jinn/ui/`.

## The idea

Jinn is the face of the computer. EndeavourOS stays underneath as it is. Before, a hand moved and a pointer moved with it. Now Saif speaks, and what he sees must follow his words, not a mouse. It should feel like magic: said, and done.

Three rules decide every question:

1. **Everything that moves has a reason.** A movement begins with a real event: a tool began, a folder was looked through, a lesson passed its test. Nothing pretends to be progress. There is no percentage where nobody knows one.
2. **One act, one picture, always the same.** 54 acts, 54 drawings, no chance in them. No drawing is used for two acts. A test checks this.
3. **Never hold up the work.** An animation may follow the work. It may not delay it.

## Beta 20: glass, water and light (31 December 2026)

- **One place, seen from different sides.** There is one night over one water. Every view is a place on it, and every pane is glass before it. So the camera moves, and pages are never exchanged like slides.
- **Still by default.** Water, Orb, sky and lighthouse rest until something real happens. A state may move; decoration may not.
- **Liquid means an amount.** Light in a jar is always how much is left or how much is done. It is used for nothing else.
- **The sky means Jinn's state**, the raft's ring means the kind, the lantern's colour means timer (green), alarm (amber), reminder (blue) or task (violet).
- **Glass**: more blur and veil the more there is to read (glass.js, PANES). One pane over another darkens the lower words.
- **One bright button** in a card, cream; everything else is glass. Amber is still his yes or no.
- Things that stand together belong together. Nothing is scattered: at home all lanterns stand on one raft, only what is near in time swims alone.
- At least 60 pictures a second on his laptop; the quality goes down before that does.

## Two voices, two colours

Colour is rank. It is only there when it says something, so nearly everything is one quiet, cold light.

| Light | Means |
|---|---|
| ice blue, white-blue | is there: the map, the floor, the frame of things |
| warm white `#fbf1dc` | his: his words, his choice, where he points |
| green `#4fe6a0` | found, or really done. Never before it is done |
| amber `#ffbf5e` | waits for his yes or no |
| red `#ff5b4d` | needs him now, or did not work |
| the colour of a kind | only on a file, to know it: PDF red, Word blue, Excel green, slides orange, film violet, sound pink |

## The parts

- **The Orb** (`scene.js`, `dial.js`) is Jinn's face while he talks with Jinn and nothing else goes on. For work it melts and runs into the core in the middle of the map. For the mind it opens and becomes the net itself. It never sits beside the work. In the middle of work it comes up small when he speaks to Jinn, and sinks in again. The small light in the bar brings it in front or puts it to the side.
- **At rest** there is only the Orb over the still floor, and one line that says what it is learning, in counted numbers; a lesson that passed flies into it. The folders lie under the surface and come up when work begins.
- **The map** (`city.js`) is the inside of this computer, not a map of a country. Every folder is a real body built out of what lies in it: Documents a tower of sheets, Downloads rings with something falling through, Music a record with the sound standing round it, Pictures a ring of frames, Videos reels, Books books in a bow, Development layers of chips, Desktop a screen with depth, any other an open chest of files. More files, more of it. No buildings, no cars, no planes, no flat icons.
- **The floor** is water at night: what stands on it is mirrored, a search and a voice go over it as waves, and Jinn swims under it with a light and a wake. No grid, no dots.
- **A folder** (`shelf` in `app.js`) opens inside Jinn: places at the side, the way at the top, every file with its real face, all large enough for a hand in the air. The file manager only when he names it.
- **The report** shows day by day what was read, who taught whom, what passed and what did not, and every exam, also when the marks go down.
- **The gate** at the edge is the internet, the only way in or out. It is closed while nothing passes.
- **Files** (`forms.js`): 20 kinds, each with a body of its own. The same body is on the card, in the air and in the glass.
- **Ways** (`flow.js`): where a thing comes from is seen. From the internet: through the gate, in pieces that join. Made here: written line by line by light from the core, the gate stays shut. Moved: lifted and set down. Sent: out through the gate. Trash: red, falls apart. Read: a line of light goes over it. Opened: towards him.
- **Other acts** (`acts.js`): one act, one picture, always the same one, in the middle of the room; what is done goes round it in order.
- **Cards** are glass, stand in a bow, show the real first page, frame or lines, and a thread of light leads to the folder. Pressed, one becomes large (picture, pages, words, sound, film, web page without scripts). Then: this one, smaller again, or not this one. By mouse, hand and voice.
- **His hand** is drawn in light where he works, or hidden: then a ray follows the pointer. What he points at is taken by a frame and answers.
- **The mind** (`stage.js`): notes by field, the models, and who taught whom; a slider shows how it grew.
- **The workbench** (`bench.js`): a phone, open models from Objaverse (`things.py`), his own .glb, .obj and .stl files. All of it turns all the way round, every part too; parts click into place.
- **The brain** (`stage.js`, from `skin` to `drawBeams`): the checked notes themselves are its skin, every field has its own region, the folds take the colour of the region they pass. Round it sit those who teach and learn. One story at a time runs between them: question, answers, who decided, what stays. When nothing happens an old one is told again, with its time. Decoration that looks like learning is a lie.
- **Islands** (`build` in `city.js`): folders are scattered by their name, always in the same spot, with water between them. Never in a ring, never so far apart that they stop belonging together.
- **The voice** (`thread.js`): the bar glows a little while somebody talks, nothing else. No line may lie over or behind the bar.
- **Jinn stays below** in Space: it does not rise when it listens. The water shows it.
- **Net** (`online` in `city.js`): light passes the gate only when a question really goes to the large model.

## Movement

- Things that are taken move as springs, not by a timetable. Letting go keeps the speed.
- A camera flight takes about a second. Rings part one after the other, the outermost first.
- At rest half of the pictures are enough. Out of sight nothing is drawn.
- Whoever has asked their system for less movement gets the same information without it.
- Aim: 60 pictures a second on an i3-1215U with Intel UHD. No video, no real blur: glow is one small picture drawn again and again.

## Words

Plain, short, in the language he uses. A button says what happens. Every button says in a tip what it does, what it is now and what to say instead. Eyes and hands say "on" or "off" in letters.

## Limits that design does not cross

- What moves is drawn on the graphics card (`paint.js`). An ordinary canvas costs 40 ms a picture in this window; only small ones, drawn once, are allowed.
- Aim: 60 pictures a second at rest and on the map, never under 40 with cards.
- Nothing says "done" before it is done. Work of unknown length creeps and waits.
- Typing is not shown; important words are; passwords, codes and card numbers never.
- Film designs are looked at, not copied. No reference picture goes into the repository.
- Reduced motion is respected. Every picture has words beside it.

## Faces (Beta 9)

Measured on 28 Dec 2026 with YuNet and SFace on 1,000 pairs of the public LFW test (one picture against one):
at 0.40 none of 500 strangers passed and 1.8 in 100 pairs of the same person were missed. Jinn compares with twelve
views and needs two pictures above 0.40 for "he", and five clear ones all below 0.22 for "somebody else"; in between
it says nothing and stays his. Off until he teaches it, only numbers are kept, never of anybody else, and it is no lock.

## References

Kept only on the laptop, in `~/.local/share/jinn/design/references/`.

| Idea taken | Used in |
|---|---|
| Places on a dark floor, tied by beams, with standing lights | Space |
| Pillars on a map with cards above them | Space, cards |
| Rings one behind the other on one axis | the body while it listens and works |
| A projector plate with rings and marks | table and workbench |
| A body drawn only as lines, an engine laid out in pieces | workbench: lines, particles, apart |
| A ring of light round the hand | workbench |
| Notes that tie themselves, a tilted disc of clouds (from `jinn-animation.zip`) | steps, mind |

## Rooms (Beta 10)

- Everything Jinn has is a room with a name (`rooms.py`), and one word brings him there and back. The page and the voice use the same list; a test checks that every room has a door.
- **Pictures** (`rooms.js`) lie in one row through the room. The row hangs on the hand: it follows at once, and thrown it runs on to the next picture. Never a grid of thumbnails first.
- **The web** is a real page inside Jinn's own window (`web_room.py`). Jinn draws only the frame, no wallpaper round it. When a question of Jinn must lie over it, a still picture stands there meanwhile.
- **The teacher** (`coach.js`) shows him his own hand with light on its bones, and only the wrong fingers are red. One sentence at a time says what to change; it is spoken only when it lasts. Each sign is tried on something real: a ring, a button, a ball and a cup.
- **The rings of the Orb** each turn round their own axis, in directions that change by chance, while Jinn listens, works or speaks. At rest they come back into one plane, one after the other.
- **The way back** (All, the chat that opens) is slow at first, like something heavy. Under his own hand everything follows at once.

## History

- **Beta 10, 28 December 2026.** The rooms above, a project of its own, Windows.

- 27 Dec 2026, late: paper cards, the hand box, the Orb beside everything, the grid floor, buildings, planes and flat line icons were tried and thrown out. Saif: “cartoon”, “same as before”, “not a country map”, “like linear icons”.
- **Beta 6, 27 December 2026.** Everything above. Before it: a glass ball with a cloud, blue panels, icons without words.

## Ideas that wait

- Other bodies than the rings, which he could choose.
- The table of folders also for music and photographs.
- The small bar with the same rings.
