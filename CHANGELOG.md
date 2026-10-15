# Changelog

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
