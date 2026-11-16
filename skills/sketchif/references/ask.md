# Before you draw

## What to find out

- **Who reads it, and what do they want to know?** This is the `question` of the drawing.
- **Which one fact belongs on every box?** Often the owner, the job or the cost.
- **Which parts?** Take only the ones that help to answer it. 25 is a lot.
- **What does it do?** One to three runs, from start to end, in the user's own words.
- **What if a part stops?** For each step, what happens without each part it needs?
- **Who will see it, and where?** On their own screen, in a meeting room, in a call, outside, on
  paper. This is the `audience`. People at their own desk need no question.

Read the user's files first. Ask only what they don't answer: one message, three
questions at most, each with the answer that you'd pick. All clear? Ask nothing. The look has its
own question later, with a picture and the logos, and it doesn't count here.

## Where names and facts come from

Stop at the first place that answers:

1. The user's own words. The source is then "you said".
2. The project's files: package files, compose files, infrastructure code, docs.
3. What you already know about a product. This is good for names and kinds, never for
   how this project uses it.
4. The product's official page, if you have web access.
5. Nobody knows: the page then shows "not known".

Name a file with its line, like `README.md:12`, and take the words as they stand there. The
script looks each one up, and the page says "found in README.md, line 12".

## Runs people care about

A run is a promise that the system makes: "a customer orders", "a new teammate gets
access". Not "service A calls service B".

- Start with the person or event that begins it, and end with what they get.
- **How long does each step really take?** Take it from logs, a plan or the user. Hours and days are
  fine: an approval can take "2 days". A long wait is a step of its own, on the part that waits. Nobody knows the
  time? Leave it out.
- **Do things really go at the same time?** Only when the code or a person says so, like `Promise.all`,
  three jobs of a build or two teams. Does the run wait for all of them, or is the first one enough?
  Steps that you don't know about stand one after the other.
- **What happens when a part is off?** Only write what someone told you or what the code shows, like a
  retry or a missing `catch`. Nobody knows? Leave the part out of `without`. That's useful too, because
  the page then shows an open question for the owner.
- **Is something only planned?** Say it in the `kind`, like "Redis, planned".
