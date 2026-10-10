# Looks

A look is small JSON that you make for this project. There is no list to choose from.

## Where a look comes from

1. The project's own style: a design file, theme file or stylesheet.
2. The user's words, like "dark, for a big screen".
3. A picture or website that the user shows.
4. Nothing: leave `look` out. The plain look is used: warm paper, black shapes, and red
   only for what matters most.

Write only what is different from the plain look:

```json
"look": {
  "name": "harbour",
  "day":   { "page": "#F7FAFC", "ink": "#10212E", "signal": "#0B6BCB" },
  "night": { "page": "#0D1820", "ink": "#EAF2F8", "signal": "#6DB6FF" },
  "font": "'IBM Plex Sans', Arial, sans-serif",
  "corner": 4
}
```

Everything can be left out:

| Field | Meaning |
| --- | --- |
| `from` | The two or three real things that it comes from |
| `font` | One font for all, or `{"title": "...", "text": "..."}` |
| `fonts` | The files of a font that travels inside the page. See below |
| `corner`, `line` | How round (0 to 28) and how thick (0 to 4) |
| `edge` | `line`, `double` like a certificate, or `block`, which stands on a darker side |
| `bar` | The head of the page is like the `page`, or dark like the `ink` |
| `paper` | One line path that repeats: `{"size": 48, "path": "M0 24h48", "wide": 1, "strong": 0.08}` |
| `sign` | One to six filled shapes on a 48 by 48 grid: `[["ink", "M4 4h40v40H4z"]]` |
| `rider` | What travels on the arrows, one filled shape on a 24 by 24 grid: `{"path": "M...", "turn": true}`. It points to the right, and `turn` lets it follow the arrow |
| `pace` | How fast the view moves, in milliseconds (200 to 1500) |
| `groups` | Your own colours for the groups, like `["#1A6E5C", "#8A4B14"]` |

Colours: `page`, `zone` (behind a group), `box`, `ink` (names, borders and dark shapes),
`quiet` (kinds and notes), `line` (arrows), `rim` (thin lines) and `signal` (the main run,
and what stops it). End every font with a common one.

`"colour": "group"` gives each group its own colour. People then see faster where a part
belongs, but the red of the main run is less loud. Use it for a big map without a run.

The script refuses a look with weak contrast and says which pair is wrong.

## More than one look

`look` is what people see first. Other ones for the same drawing go into `looks`, each with its own
id, and people choose on the page: `"looks": { "night-shift": { "name": "Night shift", ... } }`.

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
- Take the WOFF2 file with only the letters that the drawing needs (10 to 40 KB), and keep the
  licence beside it. A second file for more letters has a `range`, like `"U+0102-0103"`.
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
