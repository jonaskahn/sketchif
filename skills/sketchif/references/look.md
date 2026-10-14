# Looks

A look is the theme of one drawing: small JSON that you make from its context. There is no list to
choose from. The page's frame never changes, so people learn it once.

## Where a look comes from

Stop at the first one that answers:

1. The project's own style: a design file, theme file or stylesheet.
2. A picture or website that the user shows, or their own words, like "dark, for a big screen".
3. The context, as described below.
4. Nothing at all: leave `look` out. The plain look is red and black.

From the context:

1. Name three things that people can touch or see in exactly this business: a tool, a paper, a
   sign, a uniform, a material. No feelings, and nothing that fits every business. Write them into
   `from`, because the page shows them.
2. Take every choice from these things: page and signal colour, edge, corner, paper, sign, rider,
   font.
3. Swap test: could another business use it with no change? Then start again.
4. Red doesn't mean "bad" everywhere. For money, and for another country, ask first.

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
| `day`, `night` | The colours. Night is the same idea in the dark, not only black |
| `font` | One for all, or `{"title": "...", "text": "..."}`. End each one with a common font |
| `fonts` | The files of a font that travels inside the page. See below |
| `corner`, `line` | How round (0 to 28) and how thick (0 to 4) |
| `edge` | `line`, `double` like a certificate, or `block`, which stands on a darker side |
| `bar` | The head of the page is like the `page`, or dark like the `ink` |
| `paper` | One line path that repeats: `{"size": 48, "path": "M0 24h48", "wide": 1, "strong": 0.08}` |
| `sign` | One to six filled shapes on a 48 by 48 grid, each `[colour, path]` |
| `rider` | What travels on the arrows: one filled shape on a 24 by 24 grid that people know at 20 pixels. It points to the right, and `turn` lets it follow the arrow |
| `pace` | How fast the view moves, in milliseconds (200 to 1500) |
| `groups` | Your own colours for the groups, or `"colour": "group"` for calm ones |

Colours: `page`, `zone` (behind a group), `box`, `ink` (names, borders and dark shapes), `quiet`
(kinds and notes), `line` (arrows), `rim` (thin lines) and `signal`. The signal is the only loud
one: the main run, and what stops it. A colour that you leave out comes from the plain look, so
write all eight when the page has another tone.

The script refuses weak contrast and says which pair is wrong. It also warns, and you decide: a
main run that colour-blind people can't tell apart, a look with no real things, and what an AI
picks by habit, like violet, cream with a serif and clay, black with one neon colour, or a font
that is everywhere. A flower shop may really be violet. Then say so and keep it.

## More than one look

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

Every part has a sign for its role. For real products, read `icons.md`. A line icon is for a
general idea that needs its own sign, like a truck. It's one line path on a 24 by 24 grid:

```json
"look": { "icons": { "truck": "M3 7h11v9H3z M14 10h4l3 3v3h-7" } },
"parts": { "van": { "name": "Delivery", "icon": "truck" } }
```

Use the project's own icons first. Draw a new one with few lines, no words, and nothing outside
the grid. Still unclear? Leave it out. The name always says what the part is.
