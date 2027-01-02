# Changelog

## 1.0.2

Unreleased.

## 1.0.1

- The drawing fills a whiteboard, with one calm bar and a list of its parts.
- Controls have a refreshed look, and the dock can be resized.
- Editing actions appear beside the part that is picked.
- The guide explains the new page and editor.

## 1.0.0

- **Edit the drawing on its page.** Every page has an **Edit** button now. Add boxes and arrows, move a group with everything
  in it, put groups into groups, go inside a box and draw there, change facts, steps, icons, colours and the whole look,
  and take all of it back. The arrows find their own way, and the page draws every view again: the map, steps, lanes, processes and
  plans, and the files for draw.io, Excalidraw and Mermaid.
- **Keys, fingers and a pen.** Each action has a key that you can change, and **?** finds all of them. On phones and large tablets, everything
  to press is big enough for a finger.
- **Nothing gets lost.** The page saves into its own file where the browser allows it. `make` and `change` take those changes into the data
  first. When a person and the agent changed the same thing, nothing is saved, and the script says what it is. `--prefer
  page` or `--prefer data` decides. When an edit leaves counts that don't add up, the page says so.
- **Icon packs.** Name one, like "use Phosphor", and the general icons come from it: only the ones that the drawing needs, in line or
  filled style. A pack without a licence is refused. Its notice goes along in the page and the files, and the page says whose icons they are.
- **Nothing is made that nobody asked for.** A new drawing has one running icon and not three, and no icons that the agent drew itself.
- A box can be wide or large, and have a colour of its own. People set both in the editor.
- A page is about 350 KB bigger with the editor. `"edit": false` in the data leaves it out.
- It was tested with a program that plays a browser, and not yet by people in real browsers. Its words in Vietnamese, German, Japanese
  and Arabic wait for a reader, as before.
- Icons that people chose on a page of an older version stay.

## 0.13.0

- **Processes.** Several runs become one process: a lane for each role, a question where two ways part, and a loop when a
  way comes back. The new view **Process** draws them with the basic symbols of BPMN 2.0.2. "What if this stops?" shows
  which ways stop, and where.
- **Plans over weeks or years.** Real dates, what waits for what, and the longest chain as the strong line. Press a task
  and say how late it is, and the page shows what moves. `late FILE ROW TIME` says the same.
- **Trees and counts.** How many are left at each step and why the others left, causes of a fault, decisions, and who
  owns what. The script finds numbers that don't add up. `causes FILE PART` lists the smallest groups of causes that are
  enough.
- **To draw.io and Excalidraw, and back.** A drawing goes there in its whole look, with every smaller drawing inside.
  Change it there, and `import` brings your changes back. Facts and sources stay. `import` also makes a new drawing
  from a file that was made there, and `--dry` only says what would change. Nobody has tried it with a file saved by
  hand in the real programs yet.
- **Mermaid** has the colours of the look and a block for each smaller drawing. `export FILE svg --all` writes every
  smaller drawing, and `--bare` leaves out facts and sources for people who shouldn't read them.
- **Vietnamese, German, Japanese and Arabic.** The page, the pictures, dates, numbers and times follow `"language"` in
  the data. Arabic goes from right to left. Nobody who grew up with these languages has read them yet, and the page
  says so.
- **Better looks.** The legend names the shapes of a look. A screen has a plain bar, without the dots of a window. No
  mark stands on the name of a group any more. New warnings: cream with clay in any font, a main run that has every
  arrow, a font that most people don't have, and icons that all stand in a small dark shape.
- **Four new examples:** the day in 2017 when GitLab.com lost its database, and three drafts from other fields: a travel
  approval, a study, and a two-year plan. Argo CD and OpenTelemetry have real waits and an answer for every part.
- Times can be in years. Japanese and Chinese lines break where readers expect it.
- `check` says when a field does nothing, so a typing mistake no longer looks like an answer.
- The icons of the examples are from Lucide, and its notice is beside them now.
- For developers: the page can place boxes, find ways for arrows and change the data by itself. Nothing uses that yet.
  It's for an editor in the page. The Python tests run side by side, in about a minute.
- Old files work as before. Their legends say more, and Mermaid and draw.io files look new.

## 0.12.0

- **There is no default look any more.** The old one was a Bauhaus poster: black and red, with a font like Futura. Now
  every drawing gets a look from its own subject. Without one, the script draws nothing and tells the agent to make
  one.
- **Three colours are enough for a look:** the page, the words and the main run. The others follow from these, and so
  does the night.
- **Signs and running icons can be thin lines.** Before, only flat shapes were possible, so every sign came out as
  circles and squares.
- **Two new warnings.** One says when a look slips back to the poster: a font like Futura, pure red and thick black
  lines. The other says when a drawing has no sign or no font of its own.
- All examples have new signs and running icons, drawn with lines.
- Old pages open and look as before. When you draw one again, it keeps its own look, and only the extra theme "Red and
  black" goes. A page from before 0.6.0 and a data file without a look need a look first. Showing, checking and "what
  if this stops?" work without one.

## 0.11.0

- **Running icons are even now.** The middle of the icon is always on the line. The script and the page measure if a
  shape is the same left and right, above and below, and say which one leans.
- **Three running icons for each drawing,** from its own subject, and one is recommended. The readers choose under
  **Theme**, **Running icon**.
- **Paste your own running icon** as an SVG. The page gives it the right middle and size. It runs in the smaller
  drawings and in the video too.
- **Your icons stay in the page.** In Chrome and Edge, a page on your computer writes them into its own file, after one
  yes. In other browsers and on the web the browser remembers them, and **Save a copy** puts them into a new file. This
  counts for the icons of the parts too.
- `export FILE riders` draws the running icons big and in their real size, so that the agent sees them before you do.
- All examples have three new running icons.
- Old files look and work as before. Only a running icon beside its line moves onto it.

## 0.10.1

- **The tags in a smaller drawing** ("from Your app", "to Wheels") lie on nothing: not on each other, on words, on
  numbers or on arrows. Each one takes the nearest free place at its box.
- Boxes with their icon in a pale strip aren't black in the page any more.
- The first view shows the whole map, also an arrow that goes around the outside.
- Old files look and work as before.

## 0.10.0

- **Two editions.** Core has every feature, as before. Full adds `extras/`: eight guides for kinds of drawing, like an
  approval, an incident or an AI agent, one for reading a big project, one for a strict second look, and one for the
  paper, the sign and the rider of a look. The installers give full, and `--edition core` gives core. npx, the
  plugin and `sketchif.zip` give core.
- **Boxes keep their places when the data file changes.** Before, only a change of the page kept them. The page
  and the data file beside it are one drawing now, for `change` and `choose`.
- **`compare` sees what stops inside a smaller drawing,** and it gives the same step numbers as the picture.
- **The Theme card gives the same warnings as the script,** in the same words. In the lanes, the arrows bend as
  the look says.
- **A theme that the page saved** goes into any drawing with `choose FILE THEME.look.json`.
- `show FILE look` prints the look. `--help` names every option. An option that would do nothing says so.
- The list of signs fits into a narrow picture of what changed.
- Every rule stands in one place: for the agent, for the script and for the page. A test looks up every command,
  option, field and section that a text names.
- Old files look and work as before.

## 0.9.0

- **A drawing inside a drawing.** A box can hold a smaller drawing, and that one can hold another. Double-click
  goes in, the empty paper goes out, and the way back stands on top. One look is for all of them.
- **A run can go inside.** The page asks at the box: go inside, or pass by? Under **Inside** you choose ask me,
  always, pass by, or Manual, which asks once for each box and remembers. In the facts of a box you give it a
  setting of its own: run inside, pass by, or follow the global choice.
- **"What if this stops?" goes through all levels.** The big run says where it stops inside, and a box that is
  off puts everything inside to sleep.
- **Speeds.** Timing has Slow, Medium, Fast, Faster, Fastest and Manual, also while a run goes on. No
  point jumps.
- **The video goes inside too.** It follows your choices, and passes by a box that would ask.
- **Your own icon.** Click a part, press **Add an SVG** and paste the code. The part wears it at once, also in the
  picture, the video and the data. Code and links to other places stay out.
- **A tidier page.** Every button has a sign and a word. Export has a section for draw.io and Mermaid, and one for
  the theme and the data.
- draw.io files have a page for each drawing, with links. Mermaid draws them in their boxes.
- `show`, `without`, `change`, `check` and `compare` know places like `sched/filter`, and `export --inside` gives
  one of them alone.
- A new example, `kubernetes.json`. Old files look and work as before.

## 0.8.1

- **Calm looks.** Quiet paper, plain boxes, and one strong colour for the main run. Bright is for people who
  ask for it. The agent shows three calm looks, and each has a tint of its own.
- **The script warns when it's too much:** the page, the boxes and the run are strong together, or there are
  more than two strong box colours.
- **It knows the next habits, too.** Teal on a quiet page, only grey, a thick line with a hard edge, a line on
  one side. And it says when a drawing beside this one has almost the same colours.
- The agent looks at the finished picture first, and repairs what is louder than the main run.
- During a run, the lines and the edges of the boxes are thinner. In "what changed", the marks are, too.
- While a run goes on, the camera stays on its step, also on a phone. And the buttons of a run fit narrow pages.
- **Ten new examples** from real open-source projects, as data. Their pages are on the
  [site](https://jonaskahn.github.io/sketchif/). The old example pages are gone.

## 0.8.0

- **Several points at the same time.** A run can split into two to eight ways, and it goes on when all of
  them are there, or when the first one is. Each way has its own moving point, and who is ready waits for
  the others. The steps have the numbers 2a and 2b. The page can show them at once or one by one.
- **Points never jump.** At a box, a point follows the edge to the next arrow, in every shape. A message that
  nobody waits for is a point of its own, and a point without a next arrow walks back.
- Real times count ways that go together once. "What if this stops?" knows that one way can be enough.
- **The video works again** for drawings without a logo. It was broken since 0.7.0.
- While an answer comes back, its words have the room that they need.
- The steps, the lanes, the video, `compare` and `check` know ways too. Old files look and work as before.

## 0.7.2

- A new README with drawings of real projects, and a [site](https://jonaskahn.github.io/sketchif/) with 40 of them.
- Every version has its ZIP on GitHub, for apps that take a skill as an upload.
- The words on buttons and panels stay easy to read when a dark page has light boxes, or the other way round.
- On a phone, the names of the groups don't cover the boxes any more.

## 0.7.1

- **Words stay in their place in every font.** In a wide font like Verdana, the words get a little smaller until
  they fit, on the page and in saved pictures. Before, a step number could cover its word.
- The steps open with all their columns on a normal screen.
- In "what changed", the tags stand beside the arrows, and a part that is gone keeps its icon.
- After you change one colour, the page says "My own colours".
- The sign beside the title can come from `icons/icons.json`, like the other icons.

## 0.7.0

- **Free looks.** Any main colour, one to six colours for the boxes, and own colours for groups and lanes.
  Four new box shapes, six new edges, six places for the icon, and a title from 20 to 60. Words stay
  readable on every colour: the script picks light or dark ones.
- **You choose.** The agent makes three looks of your own drawing and recommends one. Take one, or mix
  them, like the colours of 2 with the icons of 1. The project remembers it.
- **Native icons first.** From your project, from the product, or from your business. The logo of a
  system can stand beside its title, and the credit that an owner asks for is in every picture.
- **Choose on the page, too.** Change single colours, where the icons stand, and the icon of a part. When a
  new colour makes words hard to read, the page corrects them and says so.
- **What changed** has colours that stay easy to read, and a short list of what is new.
- **Steps and lanes** have bigger words and the name of the system on top. The column about missing parts
  only comes when somebody knows something.
- draw.io and Mermaid get the colours of the boxes too.
- New commands: `looks`, `choose` and `brand`. Old files still work, and nobody has to change them.

## 0.6.0

- **A new page.** The drawing has the whole screen. Zoom with the wheel, two fingers or a double-click,
  and the view follows the run. From far you read the names, and close up you see every fact.
- **Themes from the context.** The agent makes a theme from real things of your business: colours for
  day and night, two fonts, an edge, a paper, a sign, and the thing that travels on the arrows. The
  script checks it, also for colour-blind people, and warns about what every AI page looks like.
- **Who sees it, and where?** A projector, a video call, a dark room, the sun or a printer: the Theme
  card makes colours, lines and words strong enough for it.
- **Arrows go both ways.** A big head goes in, and a small one of the same shape brings the answer. The
  moving point goes in, waits, and comes back. A dashed line means that nobody waits.
- **Times on the lines.** Press Timing to see them, and press one to change it, also on a phone. The
  drawing says where its times come from, also when they are made up.
- **Export, and a video.** A picture with a preview, or a video of the run: wide, square or tall. It's
  made in your browser. draw.io and Mermaid get the theme too.
- **Present** runs it on the full screen, and **Stop** brings you back to the whole drawing.
- **Open fonts travel inside the page**, with their source and licence. Other fonts are refused.
- Old files still work. Draw them again with `make` or `change` to get the new page.

## 0.5.0

- **Step by step.** The page switches between the map, the steps and the lanes. The steps show who
  talks to whom, how long it takes and what stops when a part is missing.
- **Lanes.** One lane for each owner or group, so people see who does what and where work changes
  hands.
- **No new data.** Both views read the runs that you already have, and the Run button plays them all.
  `export FILE svg --view steps` or `--view lanes` makes a picture.

## 0.4.0

- **What changed.** `compare OLD NEW -o changes.svg` puts two versions on one sheet: new, gone and
  changed is red, the rest is pale. A renamed part shows its old name.
- **What stops now.** The same command tries every "what if this stops?" on both versions, and says
  where the answer is different.

## 0.3.0

- **Facts are looked up.** `check FILE --sources .` reads the file and the line that each fact names,
  and says which words aren't there. The page shows "found in README.md, line 12".
- **Secrets stop the command.** A key, a token or a password is refused before anything is saved, and
  the message never repeats it.

## 0.2.0

- **Calmer drawings.** Boxes change places until few arrows cross: about 80% fewer crossings on
  200 made-up systems. A name without room gets a letter in a list. It's never lost.
- **More to see.** People, screens, doors, queues, stores and services each have their own shape.
  Every box can show one fact, and an arrow is dashed when nobody waits for an answer.
- **The main run is on the map.** Thick red arrows with step numbers, and a mark on each part that
  stops the run. The picture explains itself with a title and a list of its signs.
- **Icons of real products.** The agent looks them up for each drawing and keeps their source. An
  owner's strict rule is a question for you, once in each project. Letters are the way out.
- **Red and black by default.** Your own look still wins, and it can give each group a colour.
- **Made for a phone too.** The page fits the screen and the facts slide up. `export --tall` makes
  a narrow picture.
- **One truth.** `change` also changes the data file beside the page, and says when steps are gone.

## 0.1.0

The first version.

- **A drawing that you can run.** Press a part for its facts, follow a run step by step, and
  switch a part off to see what still works.
- **"Not known" is an answer.** Every fact has a source, and a gap is shown, never filled.
- **Real times.** Each step says how long it really takes. You can set the seconds on the
  screen for a whole run or for one step.
- **Small changes.** `change` takes only the piece that changes. Old boxes keep their places.
- **One data file, many formats.** An offline page, SVG, PNG, draw.io, Mermaid and JSON.
- **Your look.** Colours, font and icons are made for each project, with a contrast check.
- **Ready to install.** A plugin, two installers and one ZIP for apps that take uploads.
