# Trees and counts

Four kinds of drawing have a top, and things below it. All of them live on the map, so facts, icons, runs and smaller
drawings work as always. `"shape": "tree"` on top places them from the top to the bottom.

| People ask | Kind | What you add |
| --- | --- | --- |
| "How many are left at each step?" | Counts | `count`, and `why` for those who left |
| "What can cause this? What is enough for it?" | Causes | `needs` |
| "What do I do when ...?" | Decisions | `"is": "question"`, and the answers as names of links |
| "Who owns what?" | Shares | `share` |

Boxes in a tree are equally wide, and the order is the one of the data. Groups work when they hold whole rows, like
"Screening", or whole branches. When they cut through the tree, the script says so and draws a normal map. Take a
look with `"side": "none"` when the boxes are only counts, or have no icons. Then the words have the box for themselves.

A box can hang below several others. Then some arrows may cross. More than about 25 boxes: put a branch
into a smaller drawing, as `references/inside.md` says.

## How many are left

Ask for each step: how many came, how many went on, and why did the others leave? In which report or list does it stand?

```json
{
  "title": "Who took part", "shape": "tree",
  "parts": {
    "assessed": { "name": "Assessed", "count": [500, "report, page 3"] },
    "left-out": "Not included",
    "lot": { "name": "Drawn by lot", "count": [400, "report, page 3"] }
  },
  "links": {
    "assessed > lot": {},
    "assessed > left-out": { "count": [100, "report, page 3"],
                             "why": { "Didn't fit the rules": 60, "Said no": 40 } }
  }
}
```

- `count` is a whole number, or a number with its source. `[]` means that nobody knows it.
- A box shows the number that comes to it. So write it once, on the box or on its arrow. When several arrows come to
  one box, each arrow shows its own.
- `why` says that people left on this way. The box then stands at the right of the step, with the reasons inside.
  `"why": []` means that nobody knows them, and the box says it.
- The report says only who stayed? Work out who left, and write the sum into the source: "page 4: 376 got it, 358 came back".
- One number means one thing, all the way down. People become blood samples, or records become studies? Then stop
  counting there, and write the new number as a fact.
- **Found:** in and out don't add up, or the reasons don't add up to the number. Look in the source again. The report itself
  is wrong? Tell the user, and don't change a number until it fits.

For a trial, follow CONSORT 2025. It wants for each group how many got a place by lot, got what was planned, and were
counted at the end (item 22a), and who was lost or taken out, with the reasons (22b). For a trial of two
things at once, the addition to CONSORT from 2023 wants the numbers for one thing at a time: with it and without it. That also
keeps the drawing narrow. For a review of studies, follow PRISMA 2020: found, taken out before, read, left out, asked for, not found, read in full, left out with reasons,
in the review. Its template may be used again when you name it: Page MJ and others, BMJ 2021;372:n71. Put that into the
`question` or below the picture. Authors may still have to hand in the official form.

## Causes of a fault

Begin with one clear event at the top: what fails, and when. Then ask of each box: what leads to it directly? Does it need
all of that, or is one enough? Find all causes of one box before you go a row deeper. Stop at causes that somebody can check, and
say in a fact where each one comes from.

```json
{
  "title": "The cold room gets warm", "shape": "tree",
  "parts": {
    "warm": { "name": "Vaccines get warm", "needs": "any" },
    "cool": { "name": "No cooling", "needs": "all" },
    "blind": { "name": "Nobody notices", "needs": 2 },
    "main": { "name": "Main cooler stops", "facts": { "Seen": ["in March", "service report"] } },
    "spare": "Spare cooler doesn't start",
    "s1": "Sensor 1 silent", "s2": "Sensor 2 silent", "s3": "Sensor 3 silent"
  },
  "links": {
    "cool > warm": {}, "blind > warm": {}, "main > cool": {}, "spare > cool": {},
    "s1 > blind": {}, "s2 > blind": {}, "s3 > blind": {}
  }
}
```

- The arrow goes from the cause to what it leads to. The causes still stand below.
- `needs` is `"all"`, `"any"`, or how many of the causes are enough. The box gets the usual sign, and the legend names it.
- Names are events: "Pump 1 stops", not "Pump 1". On the page people press one and ask "What if this happens?".
- One cause that leads to several boxes is one part with several arrows. Two parts would hide that it is the same thing.
- `S causes FILE PART` lists the smallest groups of causes that are enough. Tell the user the ones with a single
  cause first. `S without FILE s1 s2` says what happens at the top when these two do.
- **Found:** a box with one cause only, more needed than there are, a circle, and causes that nobody explained. Nobody
  said `needs`? Then the answer is "not known". Ask, and don't guess.

The signs and the way of working follow the Fault Tree Handbook of NASA (2002). **The limit:** there are no chances
and no failure rates here. Such a drawing may teach, or begin a talk. Nobody may rely on it for safety, and you say so when
you give it. Real safety work needs people who are trained for it, and their own tools.

## Decisions

Ask: what is asked first, which answers are there, and where does each one end? Who decided these rules?

```json
"parts": { "on": { "name": "Does it switch on?", "is": "question" }, "sell": "Sell it", "fix": "Repair it" },
"links": { "on > sell": "yes", "on > fix": "no" }
```

- The answer is the name of the link: one to three words. Answers with numbers must not leave a hole: "under 50 €" and "50 € or more".
- What isn't a question is an end, or something to do on the way.
- **Found:** a question with one answer or none, an answer without words, the same answer twice, and ways that never end.
- When people go through it again and again, or several of them do the work, draw runs. For a medical or legal
  decision, only draw a rule that somebody responsible gave you.

## Who owns what

Ask for the register or the contract, and for its date. Owners stand on top.

```json
"links": { "ada > holding": { "share": ["60 %", "register, May 2026"] }, "ben > holding": { "share": [] } }
```

- `share` is a part of 100 %. `[]` means that nobody knows it.
- **Found:** more than 100 % is wrong. Less gets a line like "20 % not known", and you ask for the rest.
- A press on an owner also shows what it owns through others: 60 % of a firm that owns 50 % is 30 %. It says nothing about votes. So
  never say who "controls" something, unless a source does.
