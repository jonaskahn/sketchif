# Read a big project

For a codebase that nobody has explained to you. The goal is a drawing with sources, and not to have read
everything. Stop as soon as the question is answered.

## In this order

1. **What starts?** Compose files, deployment files, service files, `Procfile`, the `scripts` of a package
   file. Each thing that starts alone is a box. This gives most of the parts, with a line for each.
2. **What does it talk to?** Look for addresses in the settings: names that end in `_URL`, `_HOST`, `_DSN` or
   `_QUEUE`, and the example file for them. Each one is an arrow. Take the name of the setting, never its value.
3. **Where does the main run come in?** The routes, the commands or the topics that somebody listens to. Pick
   the one that the question is about, and follow only this one.
4. **Follow it from file to file.** Write a step whenever another part has to do something. Calls inside one
   program are no steps.
5. **What if it fails?** At each step, look right there: a retry, a time limit, a fallback, a `catch` that does
   nothing. That's the answer for `without`, with file and line in your notes. Found nothing? Leave it open.
6. **Who owns it?** An owners file, the readme, or who wrote most of it in the last year. The last one is a
   guess, so ask.

## What to believe

What runs beats what is written about it. So: deployment files, then code, then docs, then comments. Two of
them disagree? Draw what runs, and tell the user, because that's often the best thing that you find.

Tests say what somebody promised. Old branches, examples and generated files say nothing about today.

## Keep it small

- Search first, and open only the lines around a hit.
- After about 20 files, write down the parts that you have, and ask which of them matter.
- Several programs that look the same, like 12 workers? Read one and count the others.
- More than 25 boxes: the question is too wide, or some boxes belong inside another one.

## Before you give it

Run `S check FILE --sources .` and open every line that it can't find. Then name the two or three places
where you weren't sure. The user can answer them in a minute, and nobody else can.
