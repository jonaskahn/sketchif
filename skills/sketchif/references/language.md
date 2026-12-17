# Another language

```json
"language": "de"
```

`en` is the default. `vi`, `de`, `ja` and `ar` are there too. This changes every word that sketchif
writes itself: buttons, legends, dates, units and big numbers. What the script tells you stays English.

## When to set it

- The language that the user writes in, or the one that they ask for. When both differ, ask.
- The readers count more than the source. An English repo can have a Vietnamese drawing.
- For any other language leave it out. Then the frame is English and your names can be in any language.

## What you write

The script never translates your data. So write these in the same language: `title`, `question`,
`times`, every `name`, `kind`, `say`, `without`, group, fact and source in words, and `name`, `why` and
`from` of the look.

- Names of products, files, commands and people stay as they are: "PostgreSQL", "README.md".
- Fixed words of the data stay English: `"is": "store"`, `"stop: ..."`, `"go on: ..."`, `"takes": "2 days"`.
- Short names. German words are long: put a soft hyphen (`\u00ad`) where a long one may break, like
  `"Erstattungs\u00adsystem"`. It only shows at the end of a line.
- Say one thing always with the same word. Don't write "you" when a neutral sentence does it.
- To translate a drawing that is there, change the words and keep every id and every place.

## Letters

A font without a letter takes it from another font, and that looks broken. So check the font first:

| Language | What it needs | Fonts that people have |
| --- | --- | --- |
| Vietnamese | Letters with two marks, like ệ and ữ. Many pretty fonts lack them | Arial on Windows and a Mac, Segoe UI on Windows, Roboto on Android |
| German | ä ö ü ß. Nearly every font has them | As in English |
| Japanese | Thousands of signs | Yu Gothic on Windows, Hiragino Sans on a Mac, Noto Sans CJK JP on Android |
| Arabic | Letters that join | Arial, Segoe UI or Tahoma on Windows, Geeza Pro on a Mac, Noto Naskh Arabic on Android |

- Name them one after the other: `"'Hiragino Sans', 'Yu Gothic', 'Noto Sans CJK JP', sans-serif"`.
- A whole Japanese font has several megabytes, which is too big for a page. Put in only the signs of
  the drawing, as `references/fonts.md` says, or name common fonts.

## Arabic goes from right to left

You do nothing for it. Write the data as always: the first step is still the first one.

- The page, the steps, the lanes, a process and a plan stand in the mirror. On the map only new
  boxes are placed that way. A box with a place stays where people put it.
- Logos, icons, numbers and names in Latin letters keep their way. Digits are 0 to 9.
- A name with both, like "واجهة API", needs nothing. Write no invisible signs into the data.
- In draw.io the boxes stand where the map has them, and the inside of a box stays as in English. A
  Mermaid file only has Arabic words.

## Before you give it away

- Look at the picture: does every word fit, and is no name still in another language?
- Nobody who grew up with these languages has read the words yet, and the page says so at the end of
  its panel. Say it to the user too. Tell them they can send better words.
- Thai, Khmer and Lao are left out. They have no spaces, and only a dictionary knows where a line may end.
