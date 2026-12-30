# The builder's book: how the parts of Jinn are made, and how to make another one like them

Every recipe: what it is for, where it stands (file: names, read from the real file each time), how to make a new one, and what went wrong on the way.

## How to think when something is built: the order of the steps
words: build|logic|think|plan|how do you code|write code|architecture|design a|from scratch|লজিক|কোড লেখ|কীভাবে ভাব|প্ল্যান|বানাবে|শুরু থেকে
where: tools.py: Tool, Result; brain.py: answer; docs/ARCHITECTURE.md; docs/BETA20.md
said: আগে আপনার কথাটা এক বাক্যে ফিরিয়ে বলি, তারপর দেখি কী আগে থেকেই আছে। কাজটা চার ভাগ করি: কী জানা, কে ঠিক করে, কী দেখা যায়, কী বলা হয়। সবচেয়ে ছোট পুরো পথটা আগে বানাই, আসল সংখ্যা দিয়ে মেলাই, তারপর চেহারা। | First I say the wish back in one sentence, then I look what is there already. I split it in four: what is known, what decides, what is seen, what is said. The smallest whole way comes first, checked with real numbers, and the look after that.
1. Say the wish back in one sentence, with his own example. Write down what must NOT happen as well. What is unclear and changes the result is asked, once; everything else is looked up.
2. Look first what is there already: search the code for the words, read the whole function, and change that before something new is made beside it.
3. Take it apart: what is known (data), what decides (rules), what is seen (picture), what is said (words). Each in its own function; the rules need no picture and can be tested alone.
4. Make the smallest whole way first: one sentence that goes in, one true result that comes out. Then the other sentences, then the look.
5. Numbers from the real thing: read the real answer of the program, measure on the real computer. A guess is marked as one.
6. State lives in one place. Everybody else asks for it. What can be computed (what is left = at - now) is not stored.
7. Name a thing by what it is for. A comment says why, not what.
8. Every error has a sentence that helps him. Never go on after one as if nothing were.
9. Test what he will really say, in Bangla, Latin letters and English, and sentences that only look like it. Then look at the picture of the page itself, not only at the tests.
10. Only then say that it works, and say what was not tried.
When it fails: read the error to its end, find the first thing that is wrong and not the last, make a test that shows it, mend the cause, run all tests. After two tries of the same kind look at it from another side.

## Taking a deep wish apart
words: everything you know|represents?|personality|deep|meaning|understand me|creative|ব্যক্তিত্ব|গভীর|আমাকে বুঝে|মানে বোঝো|সৃজনশীল
where: portrait.py: known, form, checked, match
said: গভীর কথার ভেতরে কয়েকটা ইচ্ছা থাকে। একটা একটা করে আলাদা করি: কোথা থেকে জানব, কী বানাব, মানে কী, কী করা যাবে না, আর কীভাবে বুঝব ভালো হয়েছে। | A deep sentence holds several wishes. I take them apart: where I know it from, what to make, what it means, what is not allowed, and how to tell that it is good.
A long or deep sentence holds several wishes. Write them in a list: the source (“what you know of me”), the thing (a pattern), the meaning (my character), the limits (no text, no figures), the measure (when is it good?). Do each one, in this order, and check each at the end. A small brain does the same when the order stands in the code and not in its head.
What is not known is said and left out. An invented reason is worse than a missing one.

## A thing that waits for its hour: timer, alarm, reminder, task, work with a length
words: timer|alarm|reminder|task|to-?do|agenda|countdown|deadline|pomodoro|টাইমার|অ্যালার্ম|রিমাইন্ডার|টাস্ক|কাজ|কাউন্টডাউন|সময়
where: agenda.py: Agenda, when, long, match, agenda; ui/agenda.js: full, front, ring, jar; ui/city.js: drawLamps
said: প্রতিটা টাইমার বা কাজ একটা ফাইলের এক লাইন: নাম, কখন শুরু, কখন শেষ। আপনার কথা থেকে সময়টা নিজে পড়ি। কতটুকু বাকি তা জমা রাখি না, প্রতি মুহূর্তে হিসাব করি, আর সেটাই বাতির আলো হয়ে নামে। | Each timer or task is one line in a file: its name, when it began, when it ends. I read the hour out of your own words. What is left is not stored but worked out each moment, and that is the light that runs down in the lantern.
A row in one file: id, kind, text, at, made, from, part, span, run, group, state. The hour is read out of plain words by `when()`, a length by `long()`. Python only keeps and rings; the page draws. What is left is always (at - now) / (at - from), so a picture of it needs no clock of its own.
New one: 1. add the field to the row and to `shown()`. 2. teach `match()` the sentence, in Bangla, in Latin letters and in English, and one sentence that must NOT mean it. 3. give the tool a new `do`. 4. draw it from the fraction. 5. a test for every sentence.
Went wrong: “the report” and “report the bug” are not the same; two timers of the same length were taken for one; a sentence that sets something new was eaten while a question was still open. So a full new sentence always goes before an answer.

## Sorting things by what they are, and learning from his correction
words: sort|group|class|kind|category|classify|raft|ভাগ|ধরন|ক্যাটাগরি|ক্লাস|সাজাও|আলাদা
where: groups.py: of, put, named, drop
said: প্রথমে দেখি এই শব্দ আপনি আগে কোথায় রেখেছেন, তারপর শব্দের তালিকা, না মিললে “অন্যান্য”। আপনি শুধরে দিলে সেই শব্দ দুই পয়েন্ট পায়, পরেরবার নিজেই ঠিক জায়গায় রাখি। | First I look where you put such words before, then in a list of words, and otherwise it is “other”. When you correct me, the words gain points for that place, and next time I put it there myself.
First the words of what he himself has put somewhere, then a plain list of words, and what neither knows is called “other” and not guessed. A correction gives its words two points for the new place and takes one from the old place.
New one: a dictionary id: (Bangla, English, words); `of(row)` gives the id; `put()` is the only place where something is learned. His own names are kept apart from the fixed ones, so that they can be taken away again.
Went wrong: endings of Bangla words (র, ের, য়) have to be cut before two names are compared.

## A thing on the water: lantern, raft, lighthouse, ball
words: water|lantern|lamp|raft|float|glass|3d|shader|draw|lighthouse|পানি|বাতি|ভেলা|লাইট|কাচ|আঁকো|থ্রিডি
where: ui/city.js: makeLantern, drawLamps, water, at, touch; ui/glass.js: begin, end
said: বাতি, ভেলা আর বল সব গ্রাফিক্স কার্ডে আঁকা। প্রথমে পানির ওপর জায়গাটা বের করি, তারপর কাচের বাক্সটা বানাই, ভেতরের আলো সময়ের অনুপাতে নামে, আর ঢেউয়ের সাথে দোলে। ফাইল: city.js-এর makeLantern আর drawLamps। | Lanterns, rafts and the ball are drawn on the graphics card. I find the place on the water, build the box of glass, let the light in it fall with the time that is left, and rock it with the waves. It stands in city.js: makeLantern and drawLamps.
`water(px, py)` gives the place on the water under a place of the page, `at(x, y, z)` the other way, and `unit = at(...)[2] * 0.2888 * innerHeight` how many pixels one step is there. A body is a cube of 36 points made in the vertex shader; the glass, the liquid and its surface are computed in the fragment shader along the ray through the cube. Draw order: reflection, raft, body, the far ones first.
New one: one program with few uniforms (place, size, colour, state), one function that moves every number softly with `1 - exp(-dt * k)`, never a jump. The state has to mean something true: full, near, awake. If it says nothing, leave it out.
Went wrong: thick square plates and blocks like toys looked cheap; white edges ate the colour of small ones (thin the line by its size); things chased a raft that moved and fell behind (a thing on a raft goes with it).

## A place of its own: a view as Space, Plans, Mind
words: view|room|place|page|screen|space|plans|জায়গা|স্পেস|ভিউ|পেজ|রুম
where: ui/plans.js: draw, open, line; ui/app.js: look, visit; ui/stage.js: setView, pose; ui/city.js: VIEWS; rooms.py: ROOMS; onscreen.py: _VISITS
said: প্রতিটা জায়গা একটা ভিউ: ক্যামেরা কোথায় দাঁড়াবে, কী দেখা যাবে, আর কোন কথায় যাওয়া যাবে। তিনটা একসাথে লিখলেই নতুন জায়গা তৈরি। | Each place is a view: where the camera stands, what is seen, and which words lead there. With those three a new place is made.
New one: 1. its camera in VIEWS. 2. `pose()` and `setView()` in stage.js. 3. a file with give(), show(), open(), back(). 4. a line in ROOMS with its names in two languages. 5. a tile in tray.js. 6. its name in onscreen.py, so that Jinn sees whether it is open. Escape goes one step back.
Went wrong: an id that was used twice (“home” as a kind and as the raft for all) hid one of them.

## A pane of glass
words: pane|window|glass|card|panel|popup|উইন্ডো|কাচ|কার্ড|প্যানেল
where: ui/glass.js: PANES, gather; ui/ui.css
said: পেছনের পানির ছবিটা নিয়ে কাচের কিনারায় একটু বাঁকিয়ে আঁকি, তার ওপর হালকা নীল আর আলোর রেখা। তাই পেছনের ঢেউ কাচের ভেতর দিয়ে দেখা যায়। ফাইল: glass.js। | I take the picture of the water behind and bend it at the edges of the pane, with a little blue and a line of light on top, so the waves are seen through it. It stands in glass.js.
A pane is plain HTML; the glass behind it is drawn by glass.js. New one: its selector in PANES with [blur, veil], and in the CSS `html.clear` takes its background away. More text needs more blur and veil: 0.4 for a line, 0.85 for a list.
Went wrong: words of a lower pane seen through an upper one; glass.js marks that with data-over.

## A window that can be moved, put down, and found again
words: window|move|resize|minimi[sz]e|dock|harbour|tile|side by side|উইন্ডো|মিনিমাইজ|ঘাট|পাশাপাশি
where: ui/panes.js; ui/dock.js: harbour; panes.py: match; onscreen.py: STATE
said: প্রতিটা উইন্ডো নিজের জায়গা আর মাপ মনে রাখে। পাশাপাশি রাখলে পর্দাটা ভাগ হয়, নামিয়ে রাখলে ঘাটে যায়, আর নাম বললে আগের জায়গায় ফেরে। | Each window remembers its place and size. Side by side they share the screen, put down they go to the Harbour, and by name they come back to where they were.
The page tells the server which windows are open and where (onscreen.told). So “close the video” works on what is really there. New one: a kind in TILES and SIGNS, and how it opens itself again.
Went wrong: Jinn said “closed” when it was not; now it looks again before it says it.

## A sentence that works at once, without a brain
words: command|sentence|voice|quick|say|understand|phrase|কমান্ড|কথা|ভয়েস|বললে
where: commands.py; brain.py: answer; agenda.py: match; teach.py: match; ready.py: match
said: যে কথা হুবহু চেনা, সেটা ব্রেইনে পাঠাই না। শব্দের ছাঁচ মেলে গেলে সরাসরি কাজটা হয়, তাই এক সেকেন্ডও লাগে না। শুধু পুরো আর সোজা কথাই এভাবে ধরি। | A sentence that I know exactly does not go to a brain. When the pattern fits, the work is done directly, in less than a second. Only whole, plain sentences are taken that way.
`match(text)` gives (tool, values, spoken words) or None. Everything in NFC, Bangla digits turned into Latin ones. The chain in brain.answer asks each module in turn; the first that knows it does it, in a few milliseconds and offline.
New one: a full match for short sentences, never a search in the middle of a long one; and tests with sentences that look like it and mean something else.
Went wrong: “music” inside “show my Music folder” started a song; a rule that was too wide is worse than none.

## A new hand: a tool
words: tool|function|ability|skill|can you|feature|টুল|ক্ষমতা|ফিচার|পারবে
where: tools.py: Tool, Result; brain.py: _TOOLS_FOR; ui/acts.js; docs/ARCHITECTURE.md
said: একটা টুলের চারটা অংশ: নাম, কখন লাগে তার এক লাইন, কী কী তথ্য চায়, আর যে ফাংশন কাজটা করে। শেষে নিজে দেখে নেয় সত্যিই হয়েছে কি না। | A tool has four parts: a name, one line that says when it is needed, what it has to know, and the function that does it. At the end it looks whether it really happened.
A tool: name, one honest sentence when it is right, its values, an async function that gives a Result or raises ToolError with the reason, and `confirm` when it changes, sends or deletes. Result.doubt says that it was done and cannot be seen.
New one: also one drawing in acts.js, one line in ARCHITECTURE.md, and a test. The tests fail when one of them is missing.
Went wrong: a tool that says “done” without looking.

## Learning by being shown, and pressing the right place
words: teach|show|watch|click|mouse|box|mark|learn from me|শেখ|দেখিয়ে|ক্লিক|মাউস|বক্স
where: teach.py: Watch, clean, do_shown, mark_screen; system/ax_watch.py; controls.py: read, act, print_of
said: আপনি মাউস দিয়ে দেখালে কোন জিনিসে চাপলেন তার নাম লিখে রাখি, জায়গা না, আর কী টাইপ করলেন সেটাও না। পরে সেই নাম খুঁজে একই ধাপ করি, আর প্রতি চাপের পর দেখি কিছু বদলাল কি না। | When you show me with the mouse I note the name of what you pressed, never the place and never what you type. Later I look for that name, take the same steps, and look after each press whether something changed.
Programs tell the names of their buttons, because screen readers need them. So a lesson keeps names, never places on the screen, and never what he types. Doing: find by name, box, press, look whether something changed, stop at the first step that is not there.
Went wrong: a program that opens a page puts the light on something by itself; that is not his press (clean() leaves it out).

## A guide that goes one step at a time
words: guide|set ?up|first start|onboarding|step by step|wizard|সেটআপ|ধাপে ধাপে|প্রথমবার|গাইড
where: ready.py: look, help_setup; ui/ready.js: ways, test, light
said: আগে কম্পিউটারটা দেখি, তারপর যেটা বাকি শুধু সেই ধাপটা বলি, জায়গাটায় আলো ফেলি, আর হয়েছে কি না নিজে মেপে পরেরটায় যাই। | I look at the computer first, then name only the step that is missing, put a light round the place, measure whether it is done, and go on to the next.
`look()` computes from what is really there which step is open; nothing is ticked off because it was shown. The last step is a proof: the voice speaks, the ear has to understand it, every brain has to answer.

## Something that is learned and proven
words: learn|remember|improve|train|lesson|practice|শেখা|শিখ|মনে রাখ|উন্নতি|প্র্যাকটিস
where: apprentice.py; reflex.py; rehearse.py: step, exam; honest.py; study.py: report
said: আপনি একবার শেখালে নিয়মটা লিখে রাখি, একই রকম নতুন কাজে চেষ্টা করি, আর গুনে রাখি কতবার ঠিক হলো। বারবার ঠিক হলে তবেই সেটা পাকা হয়। | When you teach me something I write the rule down, try it on new work of the same kind, and count how often it was right. Only what is right again and again becomes fixed.
Only what truly happened is learned: a wrong line and a right line out of the record. A second brain that has not seen it must do better with the lesson than without. What does not help is thrown away. Notes are linked only when both were used in the same success.
Went wrong: thousands of notes about things he never asked for.

## Saying only what is true
words: honest|true|check|verify|prove|lie|সত্যি|প্রমাণ|মিথ্যা|যাচাই
where: honest.py: idle, unseen, caught; onscreen.py: STATE; live.py: Heard
said: কাজ হয়েছে বলার আগে নিজে দেখি। না দেখলে বলি “চেষ্টা করেছি, নিশ্চিত না”। কোনো সংখ্যা বানাই না, লগ থেকে পড়ি। | Before I say that something is done I look. When I cannot see it I say that I tried and am not sure. I invent no number; I read it from the log.
Before “done” is said, the thing is looked at again. What cannot be seen is said as such. Each time that Jinn is caught is counted by day.

## Quick on every computer
words: fast|slow|fps|speed|smooth|optimi[sz]e|gpu|cpu|lag|দ্রুত|স্লো|স্পিড|ল্যাগ|মসৃণ
where: ui/scene.js; ui/glass.js; system/hardware.py: advice, tune
said: কম্পিউটারটা প্রথমে মাপি, তারপর সেই মাপে কাজ নিই। কাজ বেশি হলে ছবির মান একটু কমে, গতি না। যেটা দেখা যায় না সেটা আঁকি না। | I measure the computer first and take on what fits it. When it gets much, the picture becomes a little less fine, not slower. What is not seen is not drawn.
Measure on the real computer, never guess. One small picture of noise instead of noise in the shader. The quality goes down before the pictures a second do, and is remembered. What nobody looks at is not drawn.
Went wrong: a number measured in a test browser said nothing about the real window.

## A picture made by itself, out of what is known
words: picture|image|pattern|abstract|art|colou?r|personality|draw me|ছবি|নকশা|রং|আঁকো|ব্যক্তিত্ব
where: portrait.py: known, form, paint, checked
said: আপনার সম্পর্কে যা সত্যি জানি, তার প্রতিটা থেকে একটা রেখা বা রং হয়। যেটা জানি না সেটা আঁকি না। শেষে নিজে মিলিয়ে দেখি, আর কোনটা কেন আছে সেটা বলতে পারি। | Every true thing I know about you becomes a line or a colour. What I do not know is not drawn. At the end I check it, and I can say why each part is there.
A deep wish is taken apart before anything is drawn: what is asked, what is truly known and from where, what that means, which form shows it, what is forbidden, and a check at the end. Each colour has a reason that can be told.

## Two languages
words: language|translate|bangla|english|ভাষা|বাংলা|ইংরেজি|অনুবাদ
where: ui/tongue.js: tr, LIST, RULES; tools.py; agenda.py: _tell
said: পাতার লেখার একটা অভিধান আছে, তাই বাংলা বা English যেটা বাছেন পুরোটাই সেটায় হয়। আপনার নিজের লেখা, ফাইল আর নাম কখনো বদলাই না। | The words of the page stand in a dictionary, so everything is in the language you choose. Your own words, files and names are never changed.
The words of the page are written in English and turned by a dictionary; names of his things are marked with data-his and stay. What is said aloud is written in both languages where it is made, because a dictionary cannot speak well.
