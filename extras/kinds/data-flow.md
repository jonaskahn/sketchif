# Where data goes

For questions about one kind of data: a message, a photo, an address, a payment. Often for security, for
privacy, or before a new partner gets access.

**The question** names the data and the worry: "Who can read my message on its way?" Not "our data flow".

## Parts

- **Every place where the data stops for a while:** a store, a queue, a cache, a log file, an email inbox, a
  sheet that somebody exports. The last three are the ones that people forget.
- **Every hand-over to somebody else.** That part is `outside`.
- **The person whose data it is.** They're a part, and mostly the start.

Good facts: "Can read" (everything, only the size, nothing), "Keeps it for", "Country". Put the one that
answers the worry on every box with `show`. A gap there, like "Keeps it for not known", is a finding.

Name each arrow after the data that goes through it, and not after the protocol: "address, order", not
"HTTPS". The protocol can be a fact of the arrow.

## Runs

1. **The data comes in and reaches its goal.**
2. **The data is deleted.** Follow the wish through every place from the first run. This run finds the
   most, because one copy usually stays.
3. **Somebody asks "what do you know about me?"**

## What if it stops?

- A place is off: does the data wait, get lost, or go another way? "Another way" can mean another country.
- A key or a login is gone: who can still read what is stored?

## View

The **map,** with a group for each owner or country. Data that crosses a border is then easy to see.

## Usual mistakes

- Only the main store is there, and no backup, no log and no test copy.
- "Encrypted" as a fact, with no word about who has the key.
- One arrow for "all data". Split it when a part gets less than the others.
- Real names, addresses or keys as examples. Write the kind of data.

## Done when

You can name every place where this data still is one day after somebody asks to delete it. Or the drawing says
"not known" there.
