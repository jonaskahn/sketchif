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

Colours: `page`, `zone` (behind a group), `box`, `ink` (names, borders and dark shapes),
`quiet` (kinds and notes), `line` (arrows), `rim` (thin lines) and `signal` (the main run,
and what stops it). The page can't load fonts, so end with a common one.

`"colour": "group"` gives each group its own colour. People then see faster where a part
belongs, but the red of the main run is less loud. Use it for a big map without a run.

The script refuses a look with weak contrast and says which pair is wrong.

## Line icons for general ideas

Every part has a sign for its role. For real products, read `icons.md`. A line icon is for a
general idea that needs its own sign, like a truck. It's one line path on a 24 by 24 grid:

```json
"look": { "icons": { "truck": "M3 7h11v9H3z M14 10h4l3 3v3h-7" } },
"parts": { "van": { "name": "Delivery", "icon": "truck" } }
```

Use the project's own icons first. Draw a new one with few lines, no words, and nothing outside
the grid. Still unclear? Leave it out. The name always says what the part is.
