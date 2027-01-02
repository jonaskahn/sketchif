# Before you draw

## What to find out

- **Who reads it, and what do they want to know?** This is the `question` of the drawing.
- **Which one fact belongs on every box?** Often the owner, the job or the cost.
- **Which parts?** Take only the ones that help to answer it. 25 is a lot.
- **What does it do?** One to three runs, from start to end, in the user's own words.
- **What if a part stops?** For each step, what happens without each part it needs?
- **Who will see it, and where?** On their own screen, in a meeting room, in a call, outside, on
  paper. This is the `audience`. People at their own desk need no question.

## Understand first, then ask

1. **Read** the request, the user's files, and `looks/chosen.json` when it's there.
2. **Say what you understood** in one or two sentences: what they want to see, who it's for, and what they'll do
   with it. This is their intent. Everything that you ask comes from it.
3. **Pick the questions that this case needs.** Ask only when both are true: the request and the files don't
   answer it, and another answer would change what they get. Often that's one or two. All clear? Ask nothing.
4. **Ask in one message,** each question with the answer that you'd pick, so that "yes" answers all of them.
   Then wait, and draw what they answer.

These are the usual open points. They're not a form: leave out each one that the case settles.

| Open point | Ask when | Like |
| --- | --- | --- |
| What to draw | The request fits two or more questions, sets of parts or runs | "I'd draw how an order is paid, from the customer to the receipt. Right?" |
| A saved look | `looks/chosen.json` is there, and this drawing is for something else or someone else | "Reuse the look of the project, or make new ones?" |
| The project's own style | It has colours or a font, and no look is saved | "Use your colours and font, or compare looks?" |
| Number of looks | You will make new looks | "How many looks: 1, 3 (recommended), 5, or another number?" |
| Icons and logos | The parts are known products, or the drawing goes outside the team | "Real logos, one icon pack, or simple signs?" |
| How deep | A box has steps of its own that matter, and they named no depth. Recommend one as `references/inside.md` says | "I recommend two levels inside: Payment, and its risk check. Your question is answered there. Two, or deeper?" |
| Readers and place | It may be shown to others: a meeting, a call, paper, a wall | "Who reads it, and where?" |

Something else is open and would change the drawing, like its language, the kind of drawing or the fact on each
box? Ask it in the same message.

Don't ask again what they've answered. They say "just draw it", or nobody is there to answer? Take the answers
that you'd pick, make one look, and say in one line what you chose.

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
