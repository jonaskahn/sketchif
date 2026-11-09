# A paper, a sign and a rider

Three small things say whose drawing it is, and none of them has to be loud. They come from the three real
things of the look. How to write them is in `references/look.md`. This is how to make good ones.

## The paper

A line that repeats behind everything. People should feel it and not read it.

- Take the paper that this trade really writes on: the rings of a pressure chart, the squares of a school
  book, the lines of a music sheet, the feed holes of an old printout.
- One or two strokes for each tile. The end of the line has to meet the start of the next tile: a line that leaves
  at the right on height 24 has to come in at the left on height 24.
- Big and quiet beats small and busy: a `size` from 40 to 120, and `strong` from 0.04 to 0.08.
- Many arrows on the map? Then no lines that go only across or only down, because they look like more arrows. Take
  dots, short dashes or curves.

```json
"paper": { "size": 64, "path": "M0 32c16 0 16 -10 32 -10s16 10 32 10", "wide": 1, "strong": 0.06 }
```

## The sign

It stands beside the title, about as big as a thumbnail. It isn't the logo of the project, and it doesn't look
like one of somebody else.

- One thing, seen from the side or from above. A buoy, a ticket, a key. Not a whole harbour.
- One to three filled shapes. The biggest one has the `signal` or the `ink`, and a hole or a cut in the
  colour of the `page` makes it clear.
- Half-close your eyes. Only a blob is left? Then take away details, and make the outline stranger.
- Leave 2 to 4 units of air on every side of the 48.

## The rider

The thing that travels on the arrows. It's 20 pixels big, and it moves, so only its outline counts.

- What really travels in this business: a parcel, a tram, a drop, a paper plane. For data, the plain dot is
  honest.
- It looks to the right. Something with a front needs `"turn": true`, and something that has to stay upright, like
  a cup or a person, needs `false`.
- One closed shape in the middle of the 24, and as heavy on the left as on the right. Else it seems to jump at
  corners.

## Together

One of the three may be special. The other two stay plain. Look at the finished picture from far away: when you
see the paper or the sign before the main run, make it weaker.
