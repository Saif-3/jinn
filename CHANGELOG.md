# What changed

## Beta 24, 1 January 2027, before dawn

“Let Jinn find out by itself how anything is installed and used. Give it a place like the one where I talk with you. And let it teach me, so that even a small child would understand.” And then: “plugins, MCP connections, all of it.”

- **The desk** (`ui/room.js`, `front.py`): one plain window from which all of Jinn is used, as people know it from the desktop programs of the great assistants, over his own water and with his own Orb. At the left a rail with three pages, **Chat**, **Work** and **Code**, the places of Jinn and all chats by day or project. Every large room (Space, Mind, Plans, Web, Edith, LU) opens beside it.
  - *Home*: a greeting, the weather, his day, what runs in the background, and the writing box with +, @ for files, who thinks, and when he is asked.
  - *Work*: he names the result; Jinn plans it, does every step, checks it, and hands over the files. The steps stand at the right as they happen.
  - *Code*: a project is chosen, Edith works on a copy, and every change lies beside the chat with its lines in green and red. He puts it in, leaves parts out, or throws it away.
  - *Beside the chat*: progress, what was made, what was used, and a preview of pages, pictures, PDF, tables and text.
  - A question can be changed and asked again; chats go into projects with rules of their own; Ctrl N, Ctrl K, Ctrl B, Ctrl /.
- **The page to learn** (`tutor.py`). Each chat has a thread of its own: search, rename, pin, delete and bring back. Three ways of explaining, from very simple to in depth. Under each answer: simpler, one more example, I do it myself, ask me. A command goes into the terminal beside the talk with one press; he presses Enter himself. The everyday talk stays apart.
- **A teacher.** What it is good for, a picture from daily life, the thing itself, an example, then his turn with exactly what he will see. `teach_me` makes a way of four to eight steps out of manuals and pages, a second brain looks for mistakes in it, and the steps stand beside the talk. A step is ticked when he did it; where a look can prove it, Jinn looks. What he asks to be done there is done to nine tenths, and one small safe step is left for him.
- **What was just done becomes a lesson.** “Teach me what you just did”: the record of the program, not a story about it, is what the lesson is made of.
- **So that it stays**: each step he finished is asked again after 1, 3, 7 and 21 days. A wrong answer comes back the next day.
- **His own way on.** The room does not greet with the same four things for everybody, but with what follows from what he can, where he got stuck and what he works on.
- **It notices** what he can already, where he got stuck, and what made it clear to him. He sees these notes and deletes what he likes.
- **Installing anything** (`howto.py`). When no shop, PyPI or npm has it: the maker's pages, the wiki of his system and forums are read, and steps are put together. A command that stands on none of the pages is not taken, nor one of another Linux, nor one that destroys. A script of the maker is fetched first, looked through and kept; exactly this file runs. He sees all steps and their pages before his one yes. What fails is looked up with its own error, and asked again.
- **How anything is done** (`how_to`): manuals, articles and forums, with the pages as links, and what stands on none of them is said.
- **Connections** (`mcp.py`): programs and services of others over the Model Context Protocol, both the older way and the one of July 2026. They start only after his yes to the exact command, never see Jinn's keys, may look by themselves, and ask each time before they change something.
- **Plugins** (`addons.py`): pages of know-how in the open SKILL.md form from GitHub. Only pages are fetched, no programs; a page that tells an assistant to pass over its rules is left out.

- **An error, an output, a screenshot, code that hangs** (`fixer.py`): “explain it well, think, and tell me the next fix step by step, what must be changed where.” The program finds the line that matters, reads the real place in his file, looks at programs, ports and services (only looking), reads what helped others with exactly this message, and only then a brain writes: what happened, why, the steps with the old and the new lines, how to check it, and what if it is still there. The next output is compared with the last one, so the same advice does not come twice. “Do it for me” makes a task of it, which asks before each change.
- **The notebook of solutions** (`solutions.py`): in quiet hours Jinn reads solved questions from Stack Exchange, the forums of EndeavourOS, KDE and Docker and closed issues on GitHub, those of his own errors first, and writes down what one sees, why, what helped and where it stands. Only what really stands in the page is kept. “It works now” lifts an entry, “still there” lowers it, and what failed twice is not told again.
- **The way of working, handed on** (`ways.md`): “put inside how you do what you do; that is true friendship.” Habits from Claude, read by Jinn in the chat, at work, on code and while teaching.
- **A page of a program is looked at beside the chat**, also before Edith's changes are in the project.

## Beta 23, 1 January 2027

“Although it is online the bad offline voice speaks. It opens a new WhatsApp tab though one is open. Things overlap.” And: “let it read the manual of any tool, install it, use it, and build it.” His log of the night showed the causes.

- **One voice.** Only Live spoke with the voice he chose; every typed wish, and every answer after a task, was read by the voice of this computer. Now each answer is read by the chosen voice while the internet is there. When the other one has to speak, a line says why.
- **His profile and his tabs first.** Before a page is opened, the open tabs of all his browser windows are read; an open WhatsApp is brought to the front, no second one is made. A profile is entered by the browser itself, never by pressing its name (that opened “rename”).
- **What he has forbidden stays forbidden.** “Never open Firefox again” stood in the memory while a setting opened it three times.
- **“Restart Jinn” restarts Jinn**, not the computer. It had restarted the laptop.
- **No “sent” without sending, no “I am on it” without work.** Both are caught before he sees them; the work is begun, or the truth is told.
- **Its own settings only change when he speaks of them.** While “checking” something it had turned Live off.
- **The whole web again.** Brave Search asked for a human, so only Wikipedia was left and reports said “nothing found”.
- **Room in Space.** Many folders get more water between them, the number of files stands in the sign with the name, and a sign that would stand on another one goes higher.
- **Clear glass.** Panes and buttons do not tremble any more. What lies under an open window does not show its words through it. The box for writing grows up to ten lines and becomes thick glass then; with one line the water is seen through it.
- **Any tool by its manual** (`tooling.py`): man page, --help, README, tldr. Options that do not stand in the manual are thrown away. A failed command is corrected after the manual and the lesson is kept. Tools of PyPI and npm go into a folder of their own, without root and without running foreign scripts; “curl | bash” is never run. Scanners only work inside his own network. It can build a small one of its own, examined in a closed box.
- **A net of knowledge** (`graph.py`), after ideas of [Graphify](https://github.com/Graphify-Labs/graphify) (Apache-2.0), written anew: wishes, tools, rules, facts, notes, manuals, parts and its own code in one net. Outcomes are weighed by age: proven, disputed, dead end. It examines itself on tasks it has not seen and does not advise before six of ten are right. What fails again and again chooses which manual is read next.
- **YouTube opens where he says** (`where.py`): “youtube ta brave e kholo”, “play hoor in firefox”. When he does not say it, Jinn asks and shows the choices as buttons; “the second one” or “brave e” is answer enough. What he chose holds for the next songs. No brain may choose for him.
- **“What makes this sound?”** (`sounds.py`): Jinn's own bell, players, and every program at the loudspeaker. On 31 December the reminder rang on time, Live said “not yet”, and nobody knew the bell. Now the clock of the program puts Live right.
- “Remaining time of the reminder”, “go beck”, folders by their own name, and where empty blocks in Space come from.

## Beta 22, 31 December 2026, the evening

“The voice does not hear me, or does not hold on to what we talk about.” His log of the day showed where.

- **Live no longer cuts him off.** Every pause of 0.9 seconds ended his turn, and Google answered the half of the sentence. Now the page says when he begins and when he has finished, by the melody of his voice, his last word and the pause, and before anything is sent it is certain that somebody speaks.
- **What is being done is not lost when he speaks meanwhile.** Google throws the call away then, and Jinn made up what had come of it. Now the work goes on and its end is told. The same wish twice is one piece of work.
- **After a yes or no the ears of this computer let go.** They kept the next sentence, wrote nonsense and sent it as his wish.
- **Names said in Bangla are found in English**: “পার্সোনাল প্রোফাইল” is “Personal”.
- **His yes or no is heard by Live**, also while the question is still being asked. The large ear of the laptop needed ten seconds for it. A wish that only holds a “দাও” is no yes.
- **A line that breaks forgets nothing.** Google breaks the line now and then. What had been said since the talk began was not given to the new one, so Jinn answered “you never told me”; and a sentence that was still waiting for its answer was lost. Now the new line knows everything up to that moment, and the sentence is handed over once more.
- **A wish may grow while Jinn asks.** “Make a file”, “Shall I save new file.txt?”, “no, its name is shopping list, and write rice and lentils”: the new wish takes the place of the old one, and nobody is told that something failed.
- **Longer where nobody ends, shorter where he has ended**: 2.3 seconds after “the Downloads folder…”, less than one after “what does it eat?”.
- **“Done” says what**: “KCalc বন্ধ করেছি”. Asked to close a window it has just closed, Jinn says so instead of searching for eighteen seconds.
- **Jinn does not hear itself**: its own voice out of a loudspeaker is known by its rise and fall. In the measurement one echo in a hundred gets through; comparing the waves it was one in twelve.
- **With Live open Jinn still learns**: after two silent minutes with the online brains, after fifteen with the brain of this computer.
- **Nothing is studied while he talks.** The small brain began fifty seconds after his last word, with 5 GB and two cores, and everything he asked for next was slow.
- **Words are looked for in the window he works in first**; the same word in another window was pressed. A browser that Jinn starts tells the names of its buttons.
- **Buttons are pressed by the program itself** where it tells its names, without the mouse, and the result is read from it. A press whose end is unknown is not made twice, a message neither. “Proved” needs the number of a result. These four thoughts come from NVIDIA's NOCA (Apache-2.0), written anew.

## Beta 21, 31 December 2026, the morning after

What Saif found when he used Beta 20 for the first time, and what lay behind it.

- **The eye became another eye.** After Space the large eye kept the measures of the small one there (a value that was never set back): a huge iris, no stars. And every start, every window that came back and every microphone that opened was taken for a slow computer, so the eye was drawn coarser each time, and that was remembered. Now only the room behind may be drawn with fewer points, and such moments do not count.
- **One eye in every state**, as in the film he chose. Blue, round, still rings, the same stars. What it does is told by its movement; an amber ring asks, a rose one says that something went wrong. It does not fall asleep any more.
- **The light in the sky (aura) is gone.**
- **Small was lost instead of going to the top**: once a web page had been open inside, every change of the window broke off half way.
- **The eye stood a little to the left** after the Mind, whose camera did not go back, and the words a little to the right because of the dock. Both have one middle now.
- **The windows that wait** stand beside the time, not over Views. One view, one sign.
- The menu closes when something is opened by a word; names in the water are not read through a window.
- **Jinn knows its own window by every name**: “click on Space”, “the Views folder”, “the work view”. “Where is Views?” is shown on the button itself; before, Claude's window was called to the front and the ring stood there.
- **Buttons that are only a sign** are known by their form, on this computer (icons.py). When it is not certain, numbers are drawn and he is asked; what he says is remembered with its picture.
- After Enter in a page Jinn waits until the page has really answered, and says so when it did not (YouTube: “I searched”, over the results of another search).
- **When the network fails, Jinn says so** (net.py, netline.js): no Wi-Fi, no internet, only the names, or very slow; shown as long as it lasts, said once, and again when it is back. Live hands over to the ears of this computer at once and comes back by itself. “নেট আছে?” tells how often it failed today. When the inner part of Jinn itself stops and starts again, that is shown too.
- **The Space turned black after work** in a folder inside a folder (a screenshot goes into one): such a folder has no size of its own, Jinn's place became no number, and all light there comes from Jinn. It cannot happen any more, and should a number ever be spoiled, it heals by itself.
- “Take a screenshot” took twenty seconds, because it was looked at online although nobody had asked. What lies in the trash under a name he looks for is told. Space and the other views are known to be open.
- **The program that takes pictures of the screen is held on a leash.** It hung twice, took up to 10.7 GB, and his laptop stood still for eighteen minutes.
- **Where the mouse is** the desktop tells, no model guesses.
- **Live**: it has no clock and no eyes of its own and is told so (it had said two at night at nine in the morning); “ওস্তাদ” is Claude and is handed on; calling him goes to the thing that just went wrong.

## Beta 20, 31 December 2026

- **Clear glass over living water** on every page (glass.js). The water moves a little when he speaks, types or takes the mouse, and is still otherwise. The Orb is glass with an eye; nine states; the small one beside the bar shows at once when work stands still (eye.js).
- **Light in the sky that says what Jinn does**: teal at rest, white when it listens, violet when it thinks, green when it works, amber when it asks, red after a fault. Its height is the voice.
- **Space**: round rafts far apart, things that one recognises, Jinn swims to a folder; the internet is a lighthouse that is dark when nothing goes.
- **Lanterns**: timers, alarms, reminders and tasks are jars of glass on the water; the light in them runs down with the time or fills with the work. To the front, back, left, right, more time, by voice and by mouse.
- **Small, and beside his work** (small.js, card.html): the small Jinn is a pill of night glass with a living edge, in the colours of the sky; it grows into the answer and draws back. A timer that runs and whatever is due stand over his other programs as the same lantern card; Jinn as a whole no longer comes over his work for it.
- **Plans** (plans.js, groups.py): every kind of thing on its own raft, sorted by Jinn, corrected by him and learned; name, time, kind and share done are changed there.
- **Work with a length**: “tomorrow I write the report for an hour”. It asks once for the hour, calls when it is time, and then the clock runs.
- **Watch me** (teach.py): he shows something with the mouse, and Jinn does it later, step by step, with a box round each thing and a look after each press. Names are kept, never places and never what he types.
- **Numbered boxes** round everything that can be pressed: “press five”.
- **The first start** (ready.py): one step at a time, spoken, with a light round what has to be pressed; at the end the voice speaks, the ear must understand it, and each brain must answer.
- **The builder's book** (book.py, recipes.md): how every kind of part is made, how to make another one, what went wrong; read before Jinn mends or changes itself.
- **A picture of him** (portrait.py), painted by Jinn itself out of counted facts, with a reason for every form.
- **Harbour**: windows that were put down gather by kind and open as a tree. **Ctrl+K** finds everything. **Six rooms** instead of twelve tiles. The display is in English or in Bangla.
- **An eye that feels with him** (mood.py, feel.js). Plain rules read his words on this computer: praise, blame, sadness, surprise, a joke, good night. The eye smiles, sinks its lid, grows soft, reads line by line while it searches, grows sleepy when nothing happens; the brain is told in one line how he said it. The ball itself is clear again: no net of threads, no coloured ring.
- **The line of what Jinn does now** (doing.js), with the time, how far it is, and all steps behind it. Only real steps.
- **Downloads come over the water**: a jar from the lighthouse to the raft where the file belongs, filled as far as the file has come. Where it goes: the place he names, else by its kind.
- **Arrangements of windows with a name** (setups.py).
- **Learning that proves itself** (proof.py): what Live did for him is learned from his own words and tried at night without the internet; notes shine only when they lay before an answer that was good; the report shows each day.
- **Everyday wishes need no brain** (everyday.py, sums.py), found by trying 115 wishes on his laptop.
- **Sooner**: a known or learned wish no longer waits for the large ear; plain talk carries 36 tools and a door instead of 137; the line to the online brain stays open; a model that is not there is looked for beside his question. Bangla is written by the largest free model, not by the small one.
- A step that failed and was told as done is corrected, in Live too.
- Not tried yet: Windows, watching on his own desktop, the first start on a new computer.

## Beta 19, 30 December 2026

- **Taught once, understood for the whole kind of work** (apprentice.py). When something went wrong, he explained, and then it went right, the log of that piece of work is made into one lesson: what kind of work it was, why the first way was wrong, the way that worked, with places left open for other names. Another brain that has not seen it has to do six new wishes with the lesson and without it; a lesson that does not help is not kept. Until now it kept “Downloads left, Documents right”: the example and not what it stood for.
- Told “remember it like this”, it says back in one sentence how it understood it, with another example, and asks whether that is right. His no weighs twice.
- The lesson lies before every brain, also the one on this computer and Live, and the old wrong way without a brain is not taken for such work any more.
- **Nothing is said to be done that was not.** Tried with his wishes in other words, the online brain said “the note is saved” without having called a tool, three times in nine, because it saw the same work done a minute before. That is caught before he hears it, and the tool is really called; if it is not, he is told.
- The small brain here sometimes writes the name of the tool instead of calling it. Now it only has to fill in the fields. Notes “always there, with the date”, taught once: without internet 0 of 3 new ones were right before, 3 of 3 with the lesson.
- Bangla that comes back in the letters of a neighbouring language is put back into Bangla.
- **It learns to build from nothing** (scratch.py, ground/). The list build-your-own-x became a map of 45 parts that carry all its 31 kinds: which part stands on which. In the quiet it builds one part after the other, each is examined in the closed box against something that does not come from the brain that wrote it, and only what passes is kept. “Build a database from scratch” goes the shortest way over the map and joins the parts into a program. Proven parts are given to whoever writes a program for him. With enough parts it has ideas of its own; an idea whose examination a nonsense program would pass is thrown away.
- **Claude as the master** (mentor.py). First Jinn tries everything of its own. When it is stuck it says so and asks whether it may ask Claude, over his own Claude plan; without his yes nothing goes out. The master shows the cause and the way, Jinn takes the steps itself and measures, and the rule is kept only when another brain can do new wishes with it. “Show the master your mistakes” gives a page with causes and a plan of what to learn. Not tried yet with the real Claude: that takes a question of his plan.
- **Blood Browser** (quiet.py) can be put beside Obscura for reading pages in the background: “install Blood Browser”. One version with a fingerprint, on Linux in a closed box, never with his sign-ins. Which of the two could read a site is remembered. New: the tables of a page as rows, or as a file for Excel.

## Beta 18, 30 December 2026

Made out of the log of the first ten minutes with Beta 17.

- **Any windows side by side, on the desktop and inside Jinn** (arrange.py): two, three, four or more, by name or by number, left, right, corners, rows, grid, changed about, put back. Nothing is pressed for it: every window is found or opened, the free room is measured, each gets its box, and the real places are read again before anything is said. A window that cannot be narrow gets more. Before, Super+Left and Super+Right had both gone to the same window, and it was called done. Tried on a real KDE desktop that nobody sees, with Dolphin and Konsole: 15 of 15 sentences right, 0.1 to 0.7 seconds.
- **Several folders and files at once inside Jinn** (up to four of each). Until now there was one window for each kind, so the second folder took the place of the first.
- **Where a window stands is measured** and told to every brain, never guessed from a picture.
- **It learns from what he does, and with the other brains** (rehearse.py, study.py). It had learned about category theory. Now what went wrong for him comes first, then his own wishes: one brain says them in other ways, another one has to understand them without seeing the answer, and only what both agree on is kept, also for the time without internet. Every day an exam with his own wishes says how many it understands without a large brain. It goes on when the window is shut, on the charger, and can be turned off.
- **He need not say “wrong”.** The same wish three times in ten minutes means that it was not done; a way that he refused twice for a wish is not taken a third time.
- **Asked what was, it looks into its log** and does nothing new. “What did you run in my terminal?” had been denied, though the log held eight commands. The brain on this computer and Live get the same log, and Live is corrected when it denies something.
- **Live** knows what he has taught, what he asks for most, and what was done in the last hour; a wish that Google hands on twice is done once; what he said without getting an answer is kept too.
- No recording commands at “can you hear me?”.
- **The icon in the taskbar** has a new name, because Plasma keeps the old drawing under the old one.
- Mended on the way: a room that closed slowly was taken for a new window and pushed another one out.
- Not tried yet: all of this on a real Windows, and with his own voice.

## Beta 17, 30 December 2026

- **Windows inside Jinn never lie over each other** (panes.js, dock.js). They share the room, change places, are pulled at every edge, and are moved by word. What is open stands in a dock. The web no longer opens by itself: searching happens unseen.
- **Buttons and tabs by their true names** (controls.py). Programs tell screen readers what they consist of (AT-SPI on Linux, UI Automation on Windows); the same is asked here. In a hidden desktop with a real Brave: all tabs, buttons and icons in 0.15 seconds instead of 10 to 35 by eye. An icon that had to be found by eye is known by its look the next time. A browser has to be started once with it; Jinn asks.
- **All of the mouse and keyboard** (mousekeys.py), and **a book of shortcuts** (shortcuts.py) for browsers, YouTube, WhatsApp, mail, editors, files and office, used by itself where that is quicker, looked up when missing and believed when two pages agree.
- **The truth about its own work** (honest.py). What it says is compared with what the tools reported, before he hears it. After a failure two brains and the internet look for the cause and another way; what helped is kept; the same mistake is stopped before the third time. In a trial with broken tools it had said “I clicked Save” without a click; that is caught now.
- **The code can be watched while it is written** (scribe.py, scribe.js), in a small window that he can put away while the work goes on.
- **Every day is kept in pieces** (daybook.py): “what did we do yesterday” is told from the whole day.
- **It reads its own source** (mirror.py) and explains how it was built.
- **Files are saved whole or not at all** (keep.py), read back, with the old versions kept.
- **The small Jinn is not in the way** (bar.py): eight places, a dot, fades, steps aside, is not in the picture when the screen is looked at. Dragged by hand it had never found its corner, because it stands in no list of windows; mended.
- **A question for permission lies in front of everything**, and afterwards his own window comes back.
- **Half a sentence is no order.** In voice mode a sentence that breaks off waits for its end; when it stays unclear, Jinn asks.
- **The voice to text beside a fan** (dictate.js): the end of a sentence was never heard in steady noise.
- **A new icon:** the orb and its dial as they stand inside Jinn: one light, three arcs in the same colours, on the same night blue. Drawn once more, thicker, for 16 to 32 pixels.
- Mended on the way: “a program that adds up Documents/bills.csv” had taken the table for the place of the program.
- Not tried yet: all of this on a real Windows; the real microphone and mouse.

## Beta 16, 30 December 2026

- **Jinn writes Python and works with it** (craft.py). When no tool does it, Jinn writes a small program, tries it with made-up data, runs it on his files (only to read, in a closed box without internet), corrects itself up to five times, has the result looked at by another brain, and keeps what worked as a tool of its own. The same wish again needs no brain and no internet. In quiet hours it practises on tasks that he could have. The ideas come from smolagents, Voyager and the paper CodeMem; no code was taken.
- What the trials with the real brains taught: long thinking was only forty seconds of silence; the brain that examines is bad at sums, so two programs with the same figures outweigh its objection; the sum in the program's own check can be the wrong one; `\w` cuts Bangla words apart.
- **Windows has no closed box.** There he is asked every time, it works on copies, and a program that wants the internet, other programs or to delete something is not run. Not tried on a real Windows yet.
- **Found by running through his test sheet with the real brain, and mended:** “LU, …” by voice had failed every time with “Missing: when”; “make a file called jog” made a folder; a new day of an exam stood beside the old one, and the old one was counted; “bring it back” after forgetting kept it as something new; “volume half” was only said to be done; the weather in another order of words; the name of all alarms of a row was “from”; the third largest file was 879 KB although there was one with 2.9 MB; the card “my voice is not here yet” came over the settings that he had just opened.
- **His free questions are his.** Google gives 500 a day. What Jinn learns by itself takes at most 150 of them, it practises Python at most four times a day, and a limit that lasts until tomorrow is not asked again every ninety seconds.
- **No rule that it teaches itself makes it freer.** LU had written down “execute file deletions immediately without proposing them”. It could not have done it, and now it does not keep such a rule either.

## Beta 15, 30 December 2026

Made out of the log of one night of real use (350 talks), where the same few faults came again and again.

- **A mind for whole tasks** (goal.py). For three steps or more, or when the brain finds that it needs one, Jinn looks first, makes a plan that he sees, does one thing at a time, reads what came of it, keeps notes, sends scouts for long readings, notices when it goes in circles, and is examined by another brain from the record alone before it says “done”. It can be stopped and taken up again, also after a restart. The ideas come from the public guide to Claude Code and from Codex, OpenHands, Gemini CLI and OpenCode; no code was taken.
- **LU** (lu.py): an agent that works alone in the background, also at a set hour, with the online brain or a model on this computer, writes only into its own folder, asks for everything else, and keeps rules out of its own mistakes as long as they help. After the idea of Locally Uncensored; the program itself can be opened from here.
- **Live does what it says.** It answered “I cannot see your screen” about two dozen times, and “I am trying” or “I will remember” without doing anything. Now its orders say that its hand is Jinn, and when it still only talks, the program notices and has it done. Tried with the real Google Live. What was done is not done twice.
- **Tabs** (tabs.py) are read from the browser's own files (Brave, Chrome, Edge, Firefox) instead of a picture: number, name, site. Go, find, list, close, each looked at afterwards.
- **A terminal of its own** (console.py): a window that he sees, commands go in, and what was printed is really read. With his permission common commands run at once; deleting, administrator rights, sending away and running things from the internet are always asked.
- **Understood without a model** (direct.py): small and large, closing windows, its own settings, back from the trash, what computer this is.
- **Edith** (coder.py), the coding agent, named and made ready: works on a copy, in a closed box, runs the tests before and after, asks before anything goes in. In trials with the real brain most of its edits had failed, because the brain closed its tags with the wrong word; now they are understood.
- **Questions of the Mind are checked online** (verify.py, n8n.py): his own n8n gathers the sources, two brains read them, and only what both say and what really stands in the source counts. The brains also ask each other, and what stands the check becomes a new note.
- **A page for every task** (deeds.py): done well and went wrong, apart, with the way it was done. Out of it grows a tree of ways (insight.py): first this, if that fails that, this one never. For what never worked two brains look for a way in quiet hours; it counts as proved only when it worked for him.
- **OmniRoute** (omni.py, MIT) as a further door to free models, on this computer only. He connects the providers himself.
- Several alarms in a row and several tasks at once; “write on my list: …” in Bangla; the same thing is not put on the list twice.

## Beta 14, 29 December 2026

- **Alarms, reminders, timers and things to do** (agenda.py), in Bangla, English or both, without a brain and without the internet. The time is read out of his own sentence and said back in full. What “this” was is kept with it. When it is set a card shows it and flies to the clock; when it is due it comes from there to the middle of the screen, rings and is spoken, also when Jinn is small, behind another window or in the taskbar. They outlive a restart; what was missed is told at the next start.
- **“I have set a reminder”, and nothing was set.** The online brain said so in 4 of 12 trials. Now it is really set at that moment, or it does not say it.
- **Installing programs** (installer.py): by name, or from what he wants to do. Only from the computer's own shop (winget, pacman, Flathub), only with his yes to name, maker, source and size, and “installed” is said only when the shop and the disk both show it. What worked, what failed and why, and what he refused is kept for good and goes first the next time.
- **The memory is stricter.** Out of his real talks Beta 13 had made facts of orders (“talk to me in English” became “his language is English”). Now only what he states about himself counts, never an order, a wish of the moment or something he sees.

## Beta 13, 29 December 2026

- **The memory looks after itself** (tending.py). In quiet minutes it lifts out of the talks what he told about himself, each fact with his own words as proof; gives it a branch and other words in Bangla and English; lays aside what was true for a day only; writes two lines for every day. Tried with hidden facts: 14 of 15 found, none made up. Asked in quite other words: 3 of 40 found before, 39 now (words and meaning together, all on this computer).
- **What was done once needs no brain the second time** (reflex.py): the same wish, the same in other words, and the third of two alike. Eight wishes without the internet: none right in about 7 seconds each before, all eight at once afterwards. Never for deleting, sending, buying or commands.
- **Learning from what he does himself** (follow.py), off until he wants it: programs, pages and buttons, never typing, never passwords or banks. “What am I trying to do?”, help when he is stuck, and what usually comes next.
- **What was learned goes along** (carry.py): the ZIP for Windows can hold what Jinn learned on Linux. It is taken in once and overwrites nothing.
- On, off and erase of the following go without a model: one had answered “stopped” while it went on.

## Beta 12, 29 December 2026

Everything of Beta 11 was tried for real, and what was broken there is mended. How: a second, hidden screen with a real browser, a real pointer and pages that work like Gmail, forms and settings; the real Google Live with a made voice and the line cut in the middle; the memory under load; the same talk with the version before.

- **Work on the screen.** It could not write a letter in Gmail's own window: the field for the text has no words on it, so it clicked on the subject again and again. Fields are now found by where they lie, a whole form is filled in from one look, two buttons that were read as one line are told apart, a field that stayed empty is noticed, and nothing is sent off before the filled form was looked at once more.
- **Patterns** (patterns.py): the rule behind a row of numbers, letters, days or codes, proved on every one of them; patterns learned from examples and used again (exform, MIT); his habits, counted here.
- **Thinking in branches** (branches.py): several ways, each examined, with small programs that check, wider or deeper as it pays (after Tree of Thoughts and AB-MCTS). Trees of subjects that grow, his memory as a tree, and long books that are answered from the right page (after PageIndex).
- **Who holds an office** comes from Wikidata alone and twice as quickly, also where only the country names its head.
- **Live** answers in the language of the last sentence.
- **The room.** When the conversation goes or comes, a folder, file, page or tree beside it takes the new room, gliding. From one folder to another the light tells the way: the folder sinks into its house, a way is drawn to the other one, the light runs along it, and the new folder opens where it landed.
- **“It is open” is said only after a look.** After opening a program, file, folder or page Jinn looks at the list of windows: is it there, large enough, in front? If not it says so. “Is KCalc open?” is answered from that list: in front, behind which window, in the taskbar, or not at all.
- **One mouth.** The voice of this computer and the voice of Live no longer speak at the same time (measured: 1.8 seconds together before, none now).
- **Pictures** out of words also without a graphics card, online and free (Pollinations).
- **What is said in Live is kept** like every other talk, on this computer, and Live gets the last sixteen turns of a day and a half when it begins. What he tells about himself goes into the memory also without “remember”. “remember: …” was answered with “saved” and not saved; mended.
- “What time is chemistry in my timetable?” no longer gets the time of day, and “my exam was moved to …” is kept without the word “remember”.

## Beta 11, 29 December 2026

- **The screen.** No window is refused as “private” any more. Passwords, codes, keys and the numbers of cards, accounts and papers are painted over before a picture or a text goes online; everything else is seen.
- **Work in many steps** (atwork.py): look, one step, look again. Mail goes through the browser in which he is signed in. It asks once, right before sending, paying or deleting. Tabs by their place or name.
- **Inside and outside.** “Go outside” makes Jinn the small bar and works on the desktop; “minimise Jinn” really puts it into the taskbar.
- **Memory** (memory.py): older versions, an archive, contradictions, a copy a day, mending a broken file, and a check that measures. The last sixteen turns are there again after a new start.
- **A log that writes itself** (journal.py): what was done, what failed and why, where files are, and a backlog that empties itself when something works again. Each question gets what fits from it.
- **Files.** A list of names in memory instead of a walk through the disk, and names that sound alike. Unpacking without questions. The whole path on top of every folder and file, to copy.
- **Research** (research.py): smaller questions, up to three rounds, sources with their kind and date, contradictions, how sure each answer is. It can be continued later.
- **A blind examination** (brain_exam.py) with marks, speed and cost.
- **Pictures** made (Z-Image Turbo) and sharpened (Real-ESRGAN) on this computer; Arena's ranking of models; the other free AIs by their name or by the task (studio.py).
- **Live** goes on by itself when Google ends a line, keeps what he says meanwhile, asks its questions in the same voice, and the voice of this computer is of the same kind.
- **Writing with the voice:** speak, change the text, send.
- **Camera:** a thread of its own keeps only the newest picture, a silent camera is opened again, and Windows may no longer put the program on its slow cores.
- **Windows:** no clear windows but one small mark, no planes of their own for pictures, fewer new outlines of the small bar.
- Nobody waits long for a silent online brain: after eleven seconds another one is asked.
- “Always allow this” for harmless kinds of work; commands that only look do not ask.

## 29 December 2026

### Truth about the screen, the tray, the mind (branch next; the look before is the tag look-29-dec-morning)

- One place knows what stands on the screen (onscreen.py). The page of Jinn's window reports what lies open in it, and nothing is called open or closed before it was seen there. When another window lies over Jinn's, Jinn comes forward.
- “Find / bring / open / show / refresh the website …” opens the one that exists. Before, each such sentence drew a new website.
- Websites that Jinn made move inside Jinn too. They were shown without their scripts, so their animations stood still.
- Clicks: “Save at the top right” takes the right one of two, small buttons on large screens get a second look, and Jinn looks whether anything came of the click.
- press_button: the brain can use every button of Jinn's own window by its name. What deletes, allows or downloads still needs his hand.
- When hand control goes off nothing of it stays on the screen.
- All views lie in one tray at the bottom left, and are seen to come out of it and go back.
- The mind: every field is a part of the brain with its own branched tree of notes, and the parts hold on to each other.
- The workbench has names beside the parts, a floor, light from behind and a tidier panel. The terminal shows every command as a block with its own colours, time and ending. Folders are sorted under days, kinds or letters. The conversation, the web and the icon are new.

### The new look (branch new-look; the look before is the tag base-29-dec)

- The settings are a room of their own in the large window: every page at the left, the open one at the right, and a search that knows Bangla words too.
- “Is everything ready?”: brain, microphone, ears, voice, camera and screen at one glance, each with the button that helps. The microphone can be tried there. It opens by itself the first time.
- At rest a greeting stands under the Orb with three things to ask, or with what is missing. The views have their names under them.
- Jinn's own trained brain has its own name in the list and cannot be removed by mistake.

- Hearing works on Windows: the newest PyAV no longer knew a word that faster-whisper used, so every recording failed there.
- "Stop" ends Jinn while the word is still being said, and a new wish may be spoken into its sentence. One small ear listens at a time; before, a dozen questions at once made each of them slow.
- Jinn knows what it said aloud and when, so its own voice is no longer taken for his words.
- Windows: when a switch of Windows or a missing part keeps the microphone or the camera from working, Jinn says which one and opens the page (senses.py). Errors are said also while the settings are open.
- Windows: the large window is no longer see-through, which made it flicker, and another way of drawing can be chosen in the settings.
- Windows: the camera program waited for itself while it loaded its libraries, so the camera never opened. No helper opens a black window any more, and the room is drawn at an even pace.
- When the chosen voice cannot speak another one does, and the real reason is told. Lily is gone; Grace takes her place.
- Settings, This laptop: “Copy a report” collects the state of every part and the last errors, without his words.
- A microphone can be chosen in Settings, Voice. A muted one is noticed. More kinds of cameras open.
- When the graphics fail again and again the room goes on without the moving picture instead of starting anew each time.
- Live: what he says before the line stands is heard too, and after "stop" it stays quiet.
- A whole Bengali command is understood by the small ear, without waiting for the large one.

## 28 December 2026, night

- Typing works again in the boxes for teaching, for the keys, for the names of models and for his own words: a wrong handler threw every letter away.
- Text can be copied everywhere: mark it and press Ctrl+C on any keyboard, or use the right mouse button.
- He can teach in Banglish. Ask Claude answers on the card, over his own Claude account.

- Give Jinn a picture: paste it, drop it or choose it, and ask what is wrong. "Click here" finds a cut-out piece on the screen and clicks it.
- Eyes that see, not only read: "click the green picture", "where is the gear". An online model looks when nothing sensitive is on the screen (sight.py, guard.py).
- By hand: throw to the side for the next picture or file, two hands make it larger and smaller, down puts it away, up brings it back.
- The training has 13 signs, any of them can be chosen, and it learns how he makes them. The same measures are used at work (hands.json).

## 28 December 2026, evening

- Jinn mends its own code when it is told what is wrong: proved by a test on a copy, put in after a yes, taken back when it does not start (repair.py).
- Quieter speech is heard. While it thinks it says so and shows the seconds.
- Beside the small bar websites open in his own browser, and things on the screen are clicked by name.
- Pictures come from the web, Wikimedia Commons and Openverse.
- Every room can be put down and closed by voice and by a key. Live by voice.
- Threads, memory, graphics and the brain are chosen for the computer it runs on.

## Beta 10, 28 December 2026
- A project of its own, no longer inside Freefall. One layer for Linux and Windows, one start program, one installer for each.
- Every place of Jinn by voice: home, space, mind, bench, web, settings, report and the others.
- Bangla typed in English letters is understood like Bangla. Own words: "when I say X I mean Y".
- The web inside Jinn's window, with tabs. Pictures one by one, by hand, arrow or voice.
- From a picture to a thing: a real model like it, built part by part, or the very body, cut into pieces.
- "Another model", every part turns by itself, the whole thing always fits into the picture.
- A teacher for the hand signs, live, and a mirror for teaching the face.
- The judge's card takes your own words. The tunnel to Claude.
- Live: talking without waiting through Gemini Live, as a switch. Private results never go there.
- Gemini as a second free brain. A page that downloads and removes models.
- Eyes and hands: the buttons switch at once, and say what they see. As the small bar Jinn reads the whole screen.
- Learning goes on with the online brain when the laptop is warm. The count of today is shown.
- Every ring of the Orb turns round its own axis. The chat opens and "All" goes back softly.

## Beta 9, 28 December 2026
- Two hands together, telling its owner from a stranger, a clear page when the online key ends, asking about a part on the bench.

## Beta 8, 28 December 2026
- The judge, the brain drawn from the real notes, a layer of its own that picks the tool.

## Beta 6 and 7, 27 December 2026
- The map of the folders, cards of glass, acts as moving pictures, the workbench with open 3D models.

## Beta 1 to 5, 25 to 27 December 2026
- Voice, ears, tools, the Orb, study with checked notes.
