# Looks

A look is the theme of one drawing: small JSON that you make from its context. There is no list to
choose from and no default. `make` draws nothing until the drawing has a look, and you're the one who
makes it. The page's frame never changes, so people learn it once.

## Where a look comes from

Stop at the first one that answers:

1. The user's own words, like "our blue" or "dark, for a big screen", or a picture that they show.
2. `looks/chosen.json`: what this project chose before. This drawing is for something else or someone else? Ask
   first: reuse it, or new looks (`references/ask.md`). To reuse it, write no look: `make` takes it by itself and says
   so. Only the running icon is missing there, because each drawing has its own.
3. The project's own style. `S brand .` finds its logos, icon packages, colours and fonts. A style is a colour
   with a font or a logo. Ask whether to use it or compare looks (`references/ask.md`). Only a colour? Go on to 4,
   and give one of the looks that colour.
4. The context, as described below. Then let the user choose: see "Looks to choose from".
   There is nearly always a context: the question, the words in it, the parts, the readers, the place
   where they see it. "A shop, a queue and a mail" already has a till roll, a receipt and a stamp.
5. Only a few boxes named A, B and C, and nothing else? Ask one short question: "What is it for, and who
   looks at it?" Nobody is there to answer? Take the three things from the question itself, and say so.

From the context:

1. Name three things that people can touch or see in exactly this business: a tool, a paper, a
   sign, a uniform, a material. No feelings, and nothing that fits every business. Write them into
   `from`, because the page shows them.
2. Take every choice from these things: colours, shape, edge, paper, sign, rider, font.
3. Look further than the thing itself: a place, a time of day, an old kind of print, a material.
4. Swap test: could another business use it with no change? Then start again.
5. Red doesn't mean "bad" everywhere. For money, and for another country, ask first.

## Calm first

People read a drawing to understand a system. One strong colour shows the way, and four of them hide
it. So a look is calm, unless the user or the subject asks for bright, like a poster for a children's
fair.

- **Page and groups:** a tint, light or dark. It comes from one of your three things, so it's a
  different tint in each project, and never plain grey.
- **Boxes:** most have one paper colour. At most two have a tint of their own, and it means something,
  like "here is the data".
- **One strong colour:** the signal, only for the main run. No box and no group is as strong.
- **Lines:** 1 to 1.5. A title of 26 to 36.
- Calm drawings can look very different: the tint, the title font, the shape, the edge, the paper and
  the sign say whose drawing it is.

## Nobody chose that

A look that comes to mind at once is a habit, and other drawings have it too. Forbid it, and the next
habit takes its place: after violet comes cream with clay, then black with neon, then teal, then only grey. The oldest one is
the Bauhaus poster: red, black, a font like Futura, thick lines, and signs made of flat circles and squares.
It looks like good design, and that is why it comes back in every business. So:

1. Write down the first look that you think of, and the one that you would take instead. Use neither.
2. For the page colour, the signal, the title font and the boxes, say in one word which of your three
   things it comes from. No word? Choose it again.
3. Look at the other drawings in the folder. Same project: the very same look. Another one: another
   tint, another signal and another title font. The script says when two are too much alike.

## The running icon

It moves on the arrows during a run, so people look at it more than at anything else. Make one for each
new drawing. It comes from this business: a ticket, a film frame, a coin. Make two more only when the user wants a choice.

1. **The right thing.** It fits every arrow of the main run, from the first step on. Different things move?
   Take the one that is there longest, or the tool or the paper that all of them share.
2. **Even.** The same left and right, above and below, like a wheel, a card or a gear. It then looks right in all four
   directions. Leave `turn` out.
3. **With a front** it needs `"turn": true`, and it looks to the right. Draw it from above, so that it's the same above
   and below its middle: on an arrow to the left, the page turns it by 180 degrees.
4. A pin, a drop, a cup and a letter with one flap aren't even. Take the thing from above, from behind or from the
   front.
5. Draw it with thin lines: `"line": true`, and the path is the pen. A filled shape is for a thing that is one dark
   piece, like a stamp or a coal. Only circles and squares, and it could be anything? Add what makes it this thing: the
   thread of the spool, the teeth of the gear, the fold of the letter.
6. Few details, because it's 24 pixels big: 3 or more between two lines, and a hole or a gap of 1.5 or more in a filled
   shape. There, a shape inside of another one is a hole.
7. Put it in `rider` with a `name` and a `why`. Others that the user asked for go into `riders`, without a `why`.
8. `S export drawing.json riders` draws it big and as people see it. Look at it. Would somebody name it
   without its label? What else could it be: a battery, a button, a dice? Then draw it again.

The page puts the middle of the weight on the line by itself, and `make` says when less than 90% is the same. When
you give the page, say once that **Theme**, **Running icon** takes an SVG of their own.

## The sign beside the title

It's the first thing that people see, and it's one of your three things, drawn so that somebody names it at once.
Draw it with a pen: `["ink", "M...", 2]` is a line of that width. One small part may be in the signal colour, and a
filled shape in `box` or `zone` behind the lines gives it a body. Show how the thing is made: the lid and the label of a
jar, the hook over a container. Three flat blocks are a poster, not a jar.
Nobody can name the sign at once? Then leave it out.

## Looks to choose from

Before you make new looks, ask how many, in the one message with your other questions (`references/ask.md`):

"How many looks do you want to choose from: 1, 3 (recommended), 5, or another number?"

Their number counts, up to 9. Say 9 when they ask for more. Did they say a number already? Don't ask.

1. Make that many. Make them clearly different, and all calm: light ones from different things, and a dark one
   when there are three or more. Give each its own page colour, title font and boxes. The colour of the project
   is the signal of one of them. A colourful one is only for people who ask for it.
2. One look: put it in `look`, take it, and say so in one line. Skip the next steps.
3. Put the best one in `look` and the others in `looks`. Only the best one gets a `why`: one short
   reason about this drawing, like how many parts it has and where people see it.
4. `S looks drawing.json` checks them all and draws them side by side. Fix what it says.
5. Show the picture and ask once: "Which one? You can mix them, like the colours of 2 with
   the icons of 1. I recommend 1, because ...". Put the question about strict logos in the same message.
6. Take the answer:
   - "2": `S choose drawing.json 2`
   - "colours of 2, icons of 1": `S choose drawing.json 1 --colours 2`
   - "our blue, #1F55D6": change the colour, run `looks` again, and choose.
   - "three more": make three new ones, and don't repeat a colour or a font.

The project remembers the choice in `looks/chosen.json`, so the next drawing doesn't ask again. It needs only
its own running icon: `"look": {"rider": {...}}`.

Don't ask when the user already said what they want, when they say "just draw it", or when nobody is
there to answer. Then make one look, take it, and say so in one line.

## The last look

Look at the finished picture as somebody who sees it for the first time. What do you see first? It must
be the main run. Is anything louder, or hard to read? Make it quieter, and look once more.

## The data of a look

```json
"look": {
  "name": "Harbour",
  "from": ["tide table", "orange buoy", "ship's rope"],
  "day":   { "page": "#EEF3F2", "zone": "#DCE7E5", "box": "#FFFFFF", "ink": "#0E2A33",
             "quiet": "#45606A", "line": "#4A6B75", "rim": "#8CA5AB", "signal": "#C2410C" },
  "night": { "page": "#0B1B21", "zone": "#12272E", "box": "#18323B", "ink": "#E8F0EE",
             "quiet": "#A5BABF", "line": "#9DB4BA", "rim": "#4E6A73", "signal": "#FF9A5C" },
  "font":  { "title": "'Gill Sans', 'Trebuchet MS', sans-serif", "text": "Verdana, sans-serif" },
  "corner": 4, "line": 1.5, "edge": "double",
  "sign":  [["box", "M12 24h24l4 12h-32z"], ["ink", "M12 24h24l4 12h-32zM18 24l3-14h6l3 14M16 30h16M24 10v-5", 2],
            ["signal", "M4 42c4-3 6-3 10 0s6 3 10 0 6-3 10 0 6 3 10 0", 2]],
  "rider": { "name": "Ship from above", "why": "It looks ahead, and both sides are the same",
             "path": "M2 7h12l8 5-8 5h-12zM6 10h5v4h-5z", "line": true, "turn": true },
  "riders": [{ "name": "Lifebuoy", "line": true, "path": "M2 12a10 10 0 1 0 20 0a10 10 0 1 0-20 0zM8 12a4 4 0 1 0 8 0a4 4 0 1 0-8 0zM12 2v6M12 16v6M2 12h6M16 12h6" }]
}
```

| Field | Meaning |
| --- | --- |
| `name`, `from` | One to three words, and the real things that it comes from |
| `why` | Only on the look or the running icon that you recommend: the reason, at most 160 characters |
| `day`, `night` | The colours. Night is the same idea in the dark, not only black |
| `fills` | One to six colours for the boxes. `"colour": "role"` gives them out in this order: work, screen, door, store, queue, person, question. `"group"` and `"part"` go through the groups or the parts, and with `"own"` only parts with a `colour` have one. A short list begins again |
| `zones` | Colours for the groups and the lanes, one after another |
| `groups` | Your own colours for the groups and the sides of their boxes, or only `"colour": "group"` for calm ones |
| `font` | One for all, or `{"title": "...", "text": "...", "size": 26, "weight": 700}`. The title has 20 to 60, and 300 to 900. `"names": "title"` puts the title font on the boxes too. End each one with a common font |
| `fonts` | The files of a font that travels inside the page: `references/fonts.md` |
| `shape` | `round`, or `cut`, `leaf`, `scoop` like a plaque, and `pill`. The last four need `side` as `badge`, `plain` or `none` |
| `corner`, `line` | How round (0 to 28) and how thick (0 to 4) |
| `edge` | `line`, `double` like a certificate, `block` on a darker side, `shadow`, `corners` like a technical drawing, `hand` like a pencil, `offset` with the colour beside its line, `none`, or `under` with only a line below. Take `under` only when somebody asks for it, because it looks like a web card |
| `side` | Where the icon stands: in a `solid`, `soft` or `open` strip, in a small shape (`badge`), `plain` without anything, or `none` for only words |
| `logos` | `real`, or `none` for line icons in one style |
| `ground` | Groups and rows have a `fill`, a `line`, a `dash` or `none` |
| `run`, `bend`, `head`, `number` | The main run is a `line` or a double `rail`. Arrows bend from 0 (square) to 24, their heads are 0.6 to 1.2, and step numbers are `round` or `square` |
| `bar` | The head of the page is like the `page`, or dark like the `ink` |
| `paper` | One line path that repeats: `{"size": 48, "path": "M0 24h48", "wide": 1, "strong": 0.08}` |
| `sign` | Up to six shapes on a 48 by 48 grid: `[colour, path, 2]` is a drawn line of that width (1 to 4), and `[colour, path]` a filled shape. Or the logo of the system: `{"icon": "harbor-pay"}` |
| `rider` | The running icon, as above: one path on a 24 by 24 grid. `line` draws it with a pen, and without it the path is filled. `turn` lets it follow the arrow. Left out, it's only a dot |
| `riders` | Up to eight others that people can choose. A look in `looks` without a `rider` has the one of `look` |
| `pace` | How fast the view moves, in milliseconds (200 to 1500) |

Colours: `page`, `zone` (behind a group), `box`, `ink` (names, borders and dark shapes), `quiet`
(kinds and notes), `line` (arrows), `rim` (thin lines) and `signal`. The signal is the only strong
one: the main run, and what stops it. It can be any colour. When it's too pale for the page, the script
puts a thin dark edge around it. Words on `fills` and `zones` get a light or dark colour by themselves.
`page`, `ink` and `signal` always come from you. The other five follow from them when you leave them out, and so
does the whole night. Better write all of them, because only you know the things.

The script refuses weak contrast and says which pair is wrong. It also warns, and you decide: a
main run that colour-blind people can't tell apart, a running icon that isn't even, too much that is strong at the
same time, a look with no real things, the colours of another drawing in the folder, a font that is everywhere, a font that most
people don't have, a main run that has every arrow, and the habits from "Nobody chose that". A flower shop may really be violet, and a fair may be
loud. Then say so and keep it.

## More than one look

`look` is what people see first. Others for the same drawing go into `looks`, each with its own id:
`"looks": { "night-shift": { "name": "Night shift", ... } }`. People choose on the page's Theme card.

A user who sends you the page's request for a new look gets one more in `looks`. Keep the old ones:
`S change drawing.html '{"looks": {"night-shift": {...}}}'`.

People can change a theme on the page and save it there with Export, as a file like
`shop.look.json`. `S choose drawing.html shop.look.json` puts it into a drawing.
