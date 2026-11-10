# The idea

Most drawings of systems are pictures. You look at them, nod, and nobody can say if the
system really works that way. A drawing here is a **small model that you can run**.

## Three questions, one drawing

1. **What is it?** Press a box or an arrow. You see its facts, where each fact comes
   from, and its neighbours.
2. **What does it do?** Press Run. A signal moves through the drawing, step by step. The
   page shows how long each step really takes, and how much slower or faster you see it.
3. **What if this stops?** Switch a part off. The page says at once which runs still
   work, which ones stop and where.

## "Not known" is an answer

The page never guesses. If nobody wrote what happens when a part is off, the run ends
there and says so. These gaps are often the most useful result: each one is a question
for the owner of that part.

## One story, three views

A run is written once, and the page shows it in three ways. The **map** says where things
are. The **steps** say in which order parts talk, and what stops. The **lanes** say who does
the work, and where it goes from one hand to another. Nobody writes the same story twice, so
the three can't disagree.

## The picture speaks before the press

Many people see only the picture, in a document or a chat. So the main run is on the map
with its steps, each part shows what it is by its shape, and a mark says which parts stop
the run. A list under the drawing explains every sign that's in it, and nothing else.

## Time is real

A step has a real time, from milliseconds to months. On the screen, slow steps stay
longer. So you see where the time goes, both in a payment and in an approval that waits
two days. You can set the seconds for the whole run, for one step, or for both.

## Small data, no heavy page

The AI writes only small JSON. A script places the boxes, finds the arrows, checks the
result and writes the page. The page carries its own data, so one file is enough to open,
change and send. A change is only the piece that changes.

## Rules for the code

- Written for this project. No code from another drawing tool.
- Python's standard library and plain JavaScript. Nothing to install.
- One module, one job. Checks measure the result again and trust no other module.
- No list of products, frameworks, clouds, icons or styles. They're found or made for
  each drawing.
- A guess is never shown as a fact.
- What the script and the page both know, and every rule for the agent, stands in one place.
