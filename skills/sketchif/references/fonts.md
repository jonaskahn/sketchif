# A font inside the page

A page works offline, so it can't load a font. A font that people don't have needs its files:

```json
"font": { "title": "'Cabin', 'Gill Sans', sans-serif", "text": "Arial, sans-serif" },
"fonts": { "Cabin": {
  "from": "npm: @fontsource-variable/cabin",
  "rule": "SIL Open Font License 1.1",
  "licence": "fonts/cabin-OFL.txt",
  "files": [{ "file": "fonts/cabin.woff2", "weight": "400 700" }]
} }
```

- Only open fonts. The script refuses every other one, also when the user has paid for it.
- Take the WOFF2 file with only the letters that the drawing needs (10 to 40 KB), and keep its
  licence beside it. A second file for more letters has a `range`, like `"U+0102-0103"`.
- Check that the font has all letters of the drawing. Vietnamese and Polish are often missing.
- No web access, or no open font that fits: name common fonts and leave `fonts` out.
