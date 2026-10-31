# Looks

A look is the theme of one drawing: small JSON that you make from its context. There is no list to
choose from. The page's frame never changes, so people learn it once.

## Where a look comes from

Stop at the first one that answers:

1. The user's own words, like "our blue" or "dark, for a big screen", or a picture that they show.
2. `looks/chosen.json`: what this project chose before. `make` takes it by itself and says so.
3. The project's own style. `S brand .` finds its logos, icon packages, colours and fonts.
4. The context, as described below. Then let the user choose: see "Three looks to choose from".
5. Nothing at all: leave `look` out. The plain look is red and black.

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
  different tint in each drawing, and never plain grey.
- **Boxes:** most have one paper colour. At most two have a tint of their own, and it means something,
  like "here is the data".
- **One strong colour:** the signal, only for the main run. No box and no group is as strong.
- **Lines:** 1 to 1.5. A title of 26 to 36.
- Calm drawings can look very different: the tint, the title font, the shape, the edge, the paper and
  the sign say whose drawing it is.

## Nobody chose that

A look that comes to mind at once is a habit, and other drawings have it too. Forbid it, and the next
habit takes its place: after violet comes cream with clay, then black with neon, then grey with teal. So:

1. Write down the first look that you think of, and the one that you would take instead. Use neither.
2. For the page colour, the signal, the title font and the boxes, say in one word which of your three
   things it comes from. No word? Choose it again.
3. Look at the other drawings in the folder. Same project: the very same look. Another one: another
   tint, another signal and another title font. The script says when two are too much alike.
4. At the end, look at the picture as somebody who sees it for the first time. What do you see first?
   It must be the main run. Whatever calls louder gets quieter. Then look once more.

## Three looks to choose from

A new drawing with no style of its own gets three looks and one question.

1. Make them clearly different, and all calm: two light ones from different things, and a dark one. Give
   each its own page colour, title font and boxes. Does the project have a colour? Then it's the signal of
   one of the three. A colourful one is only for people who ask for it.
2. Put the best one in `look` and the other two in `looks`. Only the best one gets a `why`: one short
   reason about this drawing, like how many parts it has and where people see it.
3. `S looks drawing.json` checks all three and draws them side by side. Fix what it says, and look at
   the picture yourself.
4. Show the picture and ask once: "Which one: 1, 2 or 3? You can mix them, like the colours of 2 with
   the icons of 1. I recommend 1, because ...". Put the question about strict logos in the same message.
5. Take the answer:
   - "2": `S choose drawing.json 2`
   - "colours of 2, icons of 1": `S choose drawing.json 1 --colours 2`
   - "our blue, #1F55D6": change the colour, run `looks` again, and choose.
   - "three more": make three new ones, and don't repeat a colour or a font.

The project remembers the choice in `looks/chosen.json`, so the next drawing doesn't ask again.

Don't ask when the user already said what they want, when they say "just draw it", or when nobody is
there to answer. Then take your own recommendation and say so in one line.

```json
"look": {
  "name": "Harbour",
  "from": ["tide table", "orange buoy", "ship's rope"],
  "day":   { "page": "#EEF3F2", "zone": "#DCE7E5", "box": "#FFFFFF", "ink": "#0E2A33",
             "quiet": "#45606A", "line": "#4A6B75", "rim": "#8CA5AB", "signal": "#C2410C" },
  "night": { "page": "#0B1B21", "zone": "#12272E", "box": "#18323B", "ink": "#E8F0EE",
             "quiet": "#A5BABF", "line": "#9DB4BA", "rim": "#4E6A73", "signal": "#FF9A5C" },
  "font":  { "title": "'Gill Sans', 'Trebuchet MS', sans-serif", "text": "Verdana, sans-serif" },
  "corner": 4, "line": 2, "edge": "double",
  "sign":  [["signal", "M24 4a14 14 0 0 1 14 14v18h-28v-18a14 14 0 0 1 14-14z"], ["ink", "M6 38h36v6h-36z"]],
  "rider": { "path": "M3 13h18l-3 6h-12z M11 4h2v8h-2z", "turn": false }
}
```

| Field | Meaning |
| --- | --- |
| `name`, `from` | One to three words, and the real things that it comes from |
| `why` | Only on the look that you recommend: the reason, at most 160 characters |
| `day`, `night` | The colours. Night is the same idea in the dark, not only black |
| `fills` | One to six colours for the boxes. `"colour": "role"` gives them out in this order: work, screen, door, store, queue, person. `"group"` and `"part"` go through the groups or the parts. A short list begins again |
| `zones` | Colours for the groups and the lanes, one after another |
| `groups` | Your own colours for the groups and the sides of their boxes, or only `"colour": "group"` for calm ones |
| `font` | One for all, or `{"title": "...", "text": "...", "size": 26, "weight": 700}`. The title has 20 to 60, and 300 to 900. `"names": "title"` puts the title font on the boxes too. End each one with a common font |
| `fonts` | The files of a font that travels inside the page. See below |
| `shape` | `round`, or `cut`, `leaf`, `scoop` like a plaque, and `pill`. The last four need `side` as `badge`, `plain` or `none` |
| `corner`, `line` | How round (0 to 28) and how thick (0 to 4) |
| `edge` | `line`, `double` like a certificate, `block` on a darker side, `shadow`, `corners` like a technical drawing, `hand` like a pencil, `offset` with the colour beside its line, `under` with only a line below, or `none` |
| `side` | Where the icon stands: in a `solid`, `soft` or `open` strip, in a small shape (`badge`), `plain` without anything, or `none` for only words |
| `logos` | `real`, or `none` for line icons in one style |
| `ground` | Groups and rows have a `fill`, a `line`, a `dash` or `none` |
| `run`, `bend`, `head`, `number` | The main run is a `line` or a double `rail`. Arrows bend from 0 (square) to 24, their heads are 0.6 to 1.2, and step numbers are `round` or `square` |
| `bar` | The head of the page is like the `page`, or dark like the `ink` |
| `paper` | One line path that repeats: `{"size": 48, "path": "M0 24h48", "wide": 1, "strong": 0.08}` |
| `sign` | One to six filled shapes on a 48 by 48 grid, each `[colour, path]`. Or the logo of the system: `{"icon": "harbor-pay"}` |
| `rider` | What travels on the arrows: one filled shape on a 24 by 24 grid that people know at 20 pixels. It points to the right, and `turn` lets it follow the arrow |
| `pace` | How fast the view moves, in milliseconds (200 to 1500) |

Colours: `page`, `zone` (behind a group), `box`, `ink` (names, borders and dark shapes), `quiet`
(kinds and notes), `line` (arrows), `rim` (thin lines) and `signal`. The signal is the only strong
one: the main run, and what stops it. It can be any colour. When it's too pale for the page, the script
puts a thin dark edge around it. Words on `fills` and `zones` get a light or dark colour by themselves.
A colour that you leave out comes from the plain look, so
write all eight when the page has another tone.

The script refuses weak contrast and says which pair is wrong. It also warns, and you decide: a
main run that colour-blind people can't tell apart, too much that is strong at the same time, a look
with no real things, the colours of another drawing in the folder, and what an AI picks by habit,
like violet, cream with a serif and clay, black with one neon colour, teal on a quiet page, only grey, a
line on one side, or a font that is everywhere. A flower shop may really be violet, and a fair may be
loud. Then say so and keep it.

## More than one look

Two drawings of one project can share a look on purpose. When they shouldn't, give each its own page
colour, title font and shape.

`look` is what people see first. Others for the same drawing go into `looks`, each with its own id:
`"looks": { "night-shift": { "name": "Night shift", ... } }`. People choose on the page's Theme card.

A user who sends you the page's request for a new look gets one more in `looks`. Keep the old ones:
`S change drawing.html '{"looks": {"night-shift": {...}}}'`.

## A font inside the page

A page works offline, so it can't load a font. A font that people don't have needs its files:

```json
"font": { "title": "'Jost', Futura, sans-serif", "text": "Arial, sans-serif" },
"fonts": { "Jost": {
  "from": "npm: @fontsource-variable/jost",
  "rule": "SIL Open Font License 1.1",
  "licence": "fonts/jost-OFL.txt",
  "files": [{ "file": "fonts/jost.woff2", "weight": "100 900" }]
} }
```

- Only open fonts. The script refuses every other one, also when the user has paid for it.
- Take the WOFF2 file with only the letters that the drawing needs (10 to 40 KB), and keep its
  licence beside it. A second file for more letters has a `range`, like `"U+0102-0103"`.
- Check that the font has all letters of the drawing. Vietnamese and Polish are often missing.
- No web access, or no open font that fits: name common fonts and leave `fonts` out.

## Line icons for general ideas

Every part has a sign for its role. A product, a team or a thing of this business has a native icon, so
read `icons.md` first. A line icon is for a general idea that has none, like a truck. It's one line path on a 24 by 24 grid:

```json
"look": { "icons": { "truck": "M3 7h11v9H3z M14 10h4l3 3v3h-7" } },
"parts": { "van": { "name": "Delivery", "icon": "truck" } }
```

Use the project's own icons first. Draw a new one with few lines, no words, and nothing outside
the grid. Still unclear? Leave it out. The name always says what the part is.
