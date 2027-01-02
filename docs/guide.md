# What you can ask

The lines below are examples. Your own words work too.

## See what connects to what

```text
draw what docker-compose.yml describes
```

You get one HTML file. It works offline, by day and by night, with a mouse, a finger or a keyboard. Press
a box or an arrow for its facts, and see where each fact comes from. Double-click a box to go close.

## Ask what still works

```text
what if the card company is down?
```

The page says which runs still work, which ones stop and where. A gap in the answer is a question for the
owner of that part.

On the page, **Parts** lists every part, also those inside other parts. Each has a switch, and a sign says whether the run stops
without it or goes on. Press `/` to find one by its name.

## Ask if it's right

```text
is this drawing still right?
```

Every fact names its source, like `README.md:12`. The script looks there and says which words it can't
find. It also stops when it sees a password or a key. It can't find all of them, so look yourself before you send a
drawing around.

## Follow it step by step

```text
show what happens when a customer orders, in 20 seconds
```

Each step shows how long it really takes, from milliseconds to years. Slow steps stay longer on the
screen. The first run is also on the map itself, in the strong colour of the look, with step numbers.

The buttons on top switch the view: **Map**, **Steps** and **Lanes**. Steps show who talks to whom.
Lanes show who does what. **Process** and **Plan** are there too when the drawing has one.

<p align="center">
  <img src="diagrams/steps.svg" alt="How Jellyfin starts a film that the TV can't play, in eight steps: each row has the sentence, the arrow between two parts, and what happens without the part that it reaches." width="820" />
</p>

Some things happen at the same time. Then one point becomes several, and each of them has its own way:

```text
show how three computers render at the same time, and the video waits for all of them
```

<p align="center">
  <img src="diagrams/ways.svg" alt="A film scene in Flamenco: steps 4a, 4b and 4c go to three computers at the same time, and step 6 waits for all of them." width="820" />
</p>

The same number means the same time. Who is ready first waits with a ring around it, and then they are one
point again. Say "the first one is enough" for two ways that race, like a cache and a database. On the page,
**One by one** shows the ways one after the other, so that you can read each of them.

Press **Timing** to see every time on its line, and change it there. Under **Motion time** you choose how fast
the run goes: Slow, Medium, Fast, Faster or Fastest, also while it runs. **Manual** is for your own times.

## See one process with all its ways

```text
draw how we approve a trip: yes, no, and what happens when something is missing
```

**Process** lays the ways on top of each other, with a lane for each role. Where two ways part, there's the question. A way
that comes back is a loop. The symbols are the basic ones of BPMN, so people who know it can read it at once.

## Plan over weeks and years

```text
draw our move to the new system: design takes 6 weeks, then building 5 months, and we go live in June
```

**Plan** shows real dates, and what waits for what. The strong line is the longest chain. It has the least room
before the end moves. Press a task and choose how late it is. The page shows what moves, and if the end moves too.

## Count, and find causes

```text
draw how many people were left at each step of our study
what is enough to make the cold room warm?
```

- **How many are left:** every step has its number, and the reasons why the others left. The script says when they don't add up.
- **Causes of a fault:** press "What if this happens?" at a cause, and see if the top happens. This is for talking and
  teaching. Nobody may rely on it for safety.
- **Decisions, and who owns what,** work in the same way.

## Go inside a box

```text
draw how Kubernetes starts my app, and show me what the scheduler does inside
```

A box with a small square in its corner holds a smaller drawing, and that one can hold another. Double-click
the box to go in, and the empty paper to come out. It can go as deep as you want. Your AI recommends
a depth, says why, and asks you.

Inside, a small map of each drawing around you stands above the drawing. The box that you went into is bright, and a
line says at which step the run waits there. Press a map to go straight back to it, over all levels at once. On a
phone, the button with the name of the drawing opens the maps.
On a long way, **+5** stands for five maps in between. Press it to see them.

<p align="center">
  <img src="diagrams/inside.svg" alt="How Kubernetes starts two copies of an app. The scheduler and the two kubelets have a small square in the corner: each holds a smaller drawing." width="820" />
</p>

When a run comes to such a box, the page asks: go inside, or pass by? Under **Inside** you choose what it does
from now on:

- **Ask me each time.**
- **Always go inside**, or **Always pass by.**
- **Manual:** it asks once for each box and remembers.

A box can also have a setting of its own. Click it, and choose **Run inside**, **Pass by** or **Follow global** in
its facts. Its own setting always comes first. **Reset every box** takes all of them away.

A video follows the same choices. It never asks, so it passes by a box that would ask.

"What if this stops?" works through all levels. Switch off a filter inside the scheduler, and the big run
says where it stops: "in Scheduler at step 2, in Filter at step 5".

## Choose how it looks

```text
draw how a new teammate starts, and let me choose the look
```

The agent first asks how many looks you want: 1, 3 (recommended), 5, or your own number, up to 9. You get them
in one picture, and one of them is recommended, with the reason. No
colour, font or sign comes with the skill: the agent takes them from the things of your business, or asks
you when it knows too little about it. They are calm: quiet paper, and one strong colour for the main run.
Want it bright? Say so. The script warns when too much is strong at once, and when a look is like the one of
another drawing beside it.
Answer in your own words: "1", "colours of 2, icons of 1", "our blue, #1F55D6" or "three more". The
project remembers your choice in `looks/chosen.json`, and the next drawing gets only a new running icon.

<p align="center">
  <img src="diagrams/looks.svg" alt="Three calm looks of one drawing: pale blue glass with a blue way, a dark evening with a green one, and planner paper with a raspberry one. The first one is recommended." width="820" />
</p>

## Give it a theme

```text
make a theme for a flower market, people see it on a big screen at 4 in the morning
```

The agent takes the theme from real things of that business. The script checks the contrast, also for
colour-blind people, and fits the colours to the place: a projector, a phone in the sun, a printer.
Readers can change it with the **Theme** button: another look, single colours, and where the icons stand.
The words on a new colour stay readable by themselves. **Export** saves such a theme as a file, and "use this
theme for the drawing" puts it into any other one. A theme can carry an open font inside the page. An
example is [a call with Jitsi Meet](https://jonaskahn.github.io/sketchif/live/jitsi.html), made from the glass wall of a meeting room.

## Edit it yourself

Press **Edit** on any page. The drawing stays as it is, and a few quiet tools come around it. Press **Done** to go back to reading.

- **Build:** choose **Box** or **Arrow**, or double-click the paper and type a name. Press the small dot beside a box for
  an arrow with a new box. The arrows find their own way around.
- **Move:** pull one box, several boxes or a whole group. Everything in a group goes along, also the groups inside it. A box that
  you pull into a group belongs to it.
- **Go inside:** double-click a box. Draw there, and the box holds a drawing of its own. Delete the last part inside, and the
  box is a plain one again. "Put it inside a new box" turns several boxes into one that holds them.
- **Change it:** a small bar stands next to what you picked: an arrow from here, go inside, its colour, what it does, duplicate
  and delete. Press `F2` to write its name on the paper, also for an arrow or a group.
- **Steps:** open them, press the plus, and press the arrows in the order of what happens.
- **Everything else** waits behind **Details**: its facts, its icon, its size and its group. It stays open until you close it.
  **Theme** on top changes the look of the whole drawing.
- **Write an arrow:** press **?** and type `Shop > Database: saves`. Boxes that aren't there yet come with it.
- **Keys:** press **?** for all actions. Type to find one, and press its key there to take another one. `V`, `P`, `A`, `G` and `S` choose
  the tools, and `Ctrl+Z` takes anything back.
- **On a phone or a tablet:** press a box to pick it, then pull it. Hold it to pick several. Two fingers move and zoom the
  paper, and a tap with two fingers takes the last thing back. A pen works beside your hand.

Your agent and you can both change a drawing. Before the script draws a page again, it takes your changes into the
data and tells what they are. When both of you changed the same thing, it asks you which one is right.

Your changes stay:

- **Chrome and Edge on a computer, with the page as a file:** press **Save into the file** and choose the page once. From
  then on, every change goes into it by itself. On a later visit, the browser may ask for your yes once more.
- **Safari, Firefox, phones, and a page on the web:** no page may write into its own file there. The browser remembers
  your changes, and **Save a copy** gives you the page with all of them inside.

A page that people should only read gets `"edit": false` in its data.

## Choose what runs on the arrows

```text
let a gear run on the arrows
```

Each drawing brings a running icon from its own subject, and more when you ask for them. Most are even: the same
left and right, above and below. One with a front turns with its arrow. So none of them leans on its line. Choose one under **Theme**, **Running icon**, or press
**Add an SVG** there and paste your own. The page puts its middle on the line and gives it the right size. A picture
in one quiet colour takes the colour of the run, and a logo keeps its own colours, on a round plate. It stays in the page
[like every other change](#edit-it-yourself).

## In your language

```text
draw it in Vietnamese
```

The whole page follows: buttons, dates, numbers and pictures. There are English, Vietnamese, German, Japanese and Arabic, and
Arabic goes from right to left. Nobody who grew up with the four new ones has read them yet. Something sounds wrong? Please say so.

## Change it in draw.io or Excalidraw

Press **Export** and take the file for draw.io or Excalidraw. Move, rename, add or delete there, also in the smaller
drawings, and save the file.

```text
I changed the drawing in draw.io, bring it back
```

Your changes come in, and every fact and source stays. The agent first says what would change. A file that somebody
else made there can become a new drawing too.

## Show it to others

**Present** runs it on the full screen. **Export** gives a picture or a video of the run, wide, square
or tall, in the theme that you see. All of it happens in the browser, and nothing is sent anywhere.

## Change a small thing

```text
add a cache between the API and the database
```

Only the piece that changes is written, and every old box keeps its place. The page and the data file beside it
change together.

## See what changed

```text
what is different from last month's drawing, and what breaks now that didn't before?
```

Both versions are on one picture. New, gone and changed parts stand out. Under it you read things like
"Without Orders DB, a customer orders: it stops at step 6. Before: it goes on, but changes."

## Use it somewhere else

```text
give me this for draw.io, and a narrow picture for my phone
```

SVG, PNG, video, draw.io, Excalidraw, Mermaid and JSON come from the same data. A smaller drawing is a page
of its own in draw.io and a frame of its own in Excalidraw, and its box is a link to it. In Mermaid it is a block of its own.

## See the products that you use

```text
draw our Spring Boot services, with icons
```

The agent takes the native icon first: from your project, from the product, or from your business. It
reads what the owner allows, keeps the source in `icons/icons.json`, and writes the credit into every
picture. Some owners limit their logo. Then it asks you once for the project, or draws letters like "Sb".
Press a part to choose another icon, or press **Add an SVG** there and paste your own. It stays in the page
[like every other change](#edit-it-yourself).

```text
use the Phosphor icons for this
```

Name any icon pack, and all general icons come from it. The agent reads its licence first, takes only the icons that this
drawing needs, and puts the notice of its owner into the page and the files. The page says whose icons they are: press "Icons: …"
in the list of signs. When your project has a pack already, that one comes first. Nobody named one? Then each part has the simple sign of its role,
and no icon is made that nobody asked for.

## Get a drawing that fits its subject

```text
draw what happened in last night's outage, for the team
```

With the full edition, the agent knows more about some kinds of drawing: a system, the way of data, an AI agent,
an approval, a release, an incident, old and new beside each other, and what one person goes through. It can
also read a big project in a good order, and give a finished drawing a strict second look. Core draws all of
this too, with fewer questions of its own. See [the two editions](install.md#two-editions).

## Try it without an agent

Open [a film in Jellyfin](https://jonaskahn.github.io/sketchif/live/jellyfin.html) in a browser. Press
**FFmpeg**, then **What if this stops?** Or use the script from the root of this repository. The
[examples](../examples) are only data, and it makes a page of each. `kubernetes.json` has drawings inside. Its times
and most of its answers to "What if this stops?" are made up.

```sh
python3 skills/sketchif/scripts/sketchif.py make examples/jellyfin.json -o jellyfin.html
python3 skills/sketchif/scripts/sketchif.py without jellyfin.html ff
```
