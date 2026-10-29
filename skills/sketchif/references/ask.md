# Before you draw

## What to find out

- **Who reads it, and what do they want to know?** This is the `question` of the drawing.
- **Which one fact belongs on every box?** Often the owner, the job or the cost.
- **Which parts?** Take only the ones that help to answer it. 25 is a lot.
- **What does it do?** One to three runs, from start to end, in the user's own words.
- **What if a part stops?** For each step, what happens without each part it needs?

- **Who will see it, and where?** On their own screen, in a meeting room, in a call, outside, on
  paper. Write it as `audience`. People at their own desk need no question.

Read the user's files first. Ask only what they don't answer: one message, three
questions at most, each with the answer that you'd pick. All clear? Ask nothing. The look has its
own question later, with a picture and the logos, and it doesn't count here.

## Where names and facts come from

Stop at the first place that answers:

1. The user's own words.
2. The project's files: package files, compose files, infrastructure code, docs.
3. What you already know about a product. This is good for names and kinds, never for
   how this project uses it.
4. The product's official page, if you have web access.
5. Nobody knows: write the fact as `[]`. The page then shows "not known".

Write a file with its line, like `README.md:12`, and take the words as they stand there. The
script looks each one up, and the page says "found in README.md, line 12".

## Runs people care about

A run is a promise that the system makes: "a customer orders", "a new teammate gets
access". Not "service A calls service B".

- Start with the person or event that begins it, and end with what they get.
- Some things go at the same time, like `Promise.all`, three jobs of a build or two teams. Write them
  as `together`, and say if the run waits for all of them or if the first one is enough.
- `takes` is the real time. Take it from logs, a plan or the user. Leave it out if
  nobody knows. Hours and days are fine: an approval can take "2 days".
- `times` on top says where these times come from. Made-up ones are `"made up"`.
- Something comes back? Give the link its `answer`, or let a step walk back with `"a < b"`.
- `without` says what happens when a part is off. Only write what someone told you or
  what the code shows, like a retry or a missing `catch`. An empty answer is useful, because
  the page shows it as an open question for the owner.
- Something is only planned? Say it in the `kind`, like "Redis, planned".
