# What a system is made of

For the first drawing of a system: its parts, its neighbours and who owns them.

**The question:** not "what is there?", because the answer is a list. Ask what the reader wants to do with
it: "Whom do I call when login is down?" or "What do I have to run myself?"

## Parts

- **One box for each thing that can stop alone:** a program, a database, a service of another company. Two
  libraries in one program stop together, so they're one box.
- **The people and systems around it.** Without them nobody sees where it begins.
- **Groups are borders that matter:** who runs it, or where it runs. Folders of the code are no border.

Three copies of the same thing are one box, with "3 copies" as a fact, unless they do different work.

The fact on every box follows from the question: the owner, where it runs, or what it costs.

## Runs

1. **The one thing that the system is there for.** For a shop that's an order, not a login.
2. **The one that hurts most when it breaks,** when it's another one.
3. **Something that nobody triggers,** like a job at night. People forget it, so it's worth a run.

A part that's in no run: is it really needed for the question? Often it belongs to another drawing.

## What if it stops?

Ask for every arrow that leaves the system. Then ask for the parts that everybody uses, like login, names
(DNS) and secrets. They stop everything, and they're missing in most drawings.

## View

The **map.** People keep it open, so put the names on it that they use in talks.

## Usual mistakes

- A box for each repository or each class. Readers need what runs, not what is written.
- "Database" with no name. Which one, and what does it keep?
- Arrows in the direction of the data in one place, and of the call in another. The arrow goes from the one
  who asks. What comes back is the `answer`.
- Tools that watch everything, like logs and metrics, with an arrow from each box. Leave them out, or make
  them a drawing of their own.

## Done when

Somebody who is new points at a box and can say what is lost when it's gone.
