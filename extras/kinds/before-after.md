# The old way beside the new one

For a move, a rewrite or a clean-up: people want to see what changes for them, before or after it happens.

**The question:** "What do I have to do, and what goes away?" A drawing for the boss asks: "What do we get?"

## Two files, one drawing

Draw the old one first, from what is there today. Copy its data file and change only what really changes.
Then the ids stay the same, and `S compare OLD NEW -o changes.svg` shows new, gone and changed in one picture.

- Keep the id when a part does the same job with another product inside: change its `name` and `kind`.
- Use a new id when the job is new, or when one part becomes two.
- The runs keep their ids too. "A customer orders" is the promise, and it's the same before and after.

Something is only a plan? Say it in the `kind` until it's there: "embedded, planned".

## Parts

Only what changes, and its direct neighbours. The rest of the system is noise here. The people who have to do
something are a part: the person who runs it, the partner who gets a new address.

## Runs

1. **The main promise,** in both files. Has it more or fewer steps? Does it need fewer parts?
2. **The move itself,** in a small drawing of its own, when it has more than two steps. Its most important
   step is the last one from which you can still go back.

## What if it stops?

Fill in `without` in both files. `compare` then says the sentence that decides: "Without X it stops now.
Before, it went on." That can be the price of the new way, and nobody likes to find it later.

## View

The picture from `compare` for a meeting. The two pages beside each other for people who want to press.

## Usual mistakes

- The old one is drawn ugly, so that the new one wins. Same look, same care, same level of detail.
- Everything gets a new id. Then everything is gone and everything is new, and nobody sees the change.
- The new one is complete, and the time in the middle is missing, when both run.
- "Simpler" as the result. Count it: fewer parts, fewer steps, fewer things that can stop it.

## Done when

The lines of `compare` are the same ones that you would write into the news for the people it touches.
