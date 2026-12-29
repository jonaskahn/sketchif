# When people edit on the page

Every page has an **Edit** button. People add, move, group, connect, rename and delete there, go inside a box, change steps
and looks, and undo it all. You don't do that for them on the page: you work with the data, as always. This guide
is about both of you working on one drawing.

## Their changes are in the page

The page saves into its own file in Chrome and Edge on a computer, after one yes. In other browsers and on a phone, people
send you a copy of the page. Either way the page holds the newest data, and a list of what is new.

- `S show`, `S check`, `S export` and `S change` on a page use the newest data. There is nothing to do first.
- `S make drawing.json` and `S change` take the changes of the page beside it into the `.json` first, and say so: "Took 7
  changes that people made on drawing.html." Tell the user the lines below it.
- They sent a copy with another name? Put it beside the data as `drawing.html`, and run `S make drawing.json`.
- Boxes that people moved stay where they are. Never move them back.

## Both changed the same thing

Then nothing is saved, and each line says what the page has, what the data has, and what it was before:

```text
Fix: parts > db > name: the page has "Orders", shop.json has "Order store", and before it was "DB".
```

1. Show the user these lines, in plain words. Ask which one is right, once for all of them.
2. One side is right everywhere: `S make shop.json --prefer page`, or `--prefer data`.
3. It differs: write the right words of the page into `shop.json` first, and then use `--prefer data` for the rest.

Never choose for them, not even when your own change looks better.

## What the page can't do

- It brings no icon pack from the web. People type a name under **Icon pack**, and the page writes the words for you.
  Then `icons.md` says how.
- It looks up no facts and no licences. A fact that people write there has no source yet: ask where it comes from.
- In a tree with counts, questions or causes, a deleted box can leave numbers that don't add up. The page says it, and
  `make` takes the edit and then stops with the same words. Ask for the right numbers, write them into the data, and run `make` again.
- Plans, processes and ways at the same time are drawn again from the data, but people change their tables only through you.

`"edit": false` at the top of the data leaves the editor out, for a page that is only there to read. It is also about 350 KB
smaller then.
