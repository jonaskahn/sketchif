# A plan over time

What happens when, with real dates: a move, a project, an event. People see each task in its row, the longest chain
as the strong line, and what moves when one task is late. A plan is a table of its own, `plans`, beside `parts` and `runs`.

## When

- "When is it done?", "what waits for what?", "what if this is late?": a plan.
- "What happens, step by step, in seconds or hours?": a run. Its steps can have real times too.
- Only a list of dates, and nothing waits for anything: a plan with points in time is fine, but a table may be enough.

A drawing still needs at least one part. Make the parts from the people who do the work and the things that they change.
Then `by` and `part` lead from a row to the map.

## What to ask

1. What is the last thing that must happen, and is its day fixed? Who fixed it?
2. For each task: who does it, how long does it take, and what must be done before it can start?
3. Which days can't move: a contract, a holiday, a permit?

Never make up a length or a date. Leave it out, and `make` says "Nobody said how long this takes". Ask that person next.
A plan with 8 to 20 rows is easy to read. A long one can be two plans, or a part can hold a smaller drawing with a plan of its own.

## The data

```json
"plans": {
  "move": { "name": "Move to the new system", "rows": {
    "design": { "name": "Design", "by": "team", "from": ["2027-01-04", "plan.md:12"], "takes": "6 weeks" },
    "build": { "name": "Build", "by": "maker", "part": "shop", "after": ["design"], "takes": "5 months" },
    "tested": { "name": "All tests are green", "after": ["build"], "takes": "0 days" },
    "live": { "name": "Go live", "after": ["tested"], "on": ["2027-09-01", "contract.pdf"] }
  } }
}
```

| Field | Meaning |
| --- | --- |
| `name` | What is done. A few words. The name of the plan stands below the title, where the map has the `question`. So a draft says there that it is one |
| `by` | Who does it: a part or a group of the drawing |
| `part` | The part that it changes. People can go there from the row |
| `after` | A list: the rows that must be done first |
| `from` | The day when a task starts, with its source. Leave it out when the task starts as soon as the others are done |
| `takes` | How long: `3 days`, `6 weeks`, `5 months`, `1 year`. Whole numbers |
| `on` | The day of a point in time, with its source. A point has no `takes` |

A point without a fixed day has `"takes": "0 days"`. `"times"` on top says where the lengths come from.

## The rules

- A task goes on until the end of its last day. The next one starts the day after.
- Weeks and days are exact. Months and years follow the calendar: a month after 31 January is the last day of February.
- Every day counts. The script knows no weekends and no holidays, so "10 working days" is `2 weeks`.
- A point may be on the last day of the work before it. One that begins something new comes the day after.
- A task with a `from` never starts earlier, also when the others are done. It starts later when they are late.
- The rows go about from the first day to the last one. Some move a few places, so that the arrows stay short. Their order
  in the data doesn't matter.
- A row is work. "You can save your files until 15 July" is a fact. As a row, it ends on the last day and becomes the
  longest chain, but it decides nothing.
- The longest chain goes back from the end, each time to the row with the least room.

`Fix:` lines are dates that can't be true together: change a date, a length or the order, and ask who is right.

## What if this is late?

`S late FILE build "1 month"` says what moves, to which day, and if the end moves. In a file with several plans, write
`move/build`. For a plan in a smaller drawing, write the way down: `shop/move/build`. Late means that the row ends later. Its own start stays.
On the page, people press a row and choose how late it is. The numbers are the same.

`S export FILE svg --view plan` draws it, and `--run ID` takes another plan than the first one.

## Is it a good plan?

The audit office of the US names ten practices for schedules (GAO-16-89G). A drawing can check some of them:

| Practice | Here |
| --- | --- |
| All tasks are in it | Ask: "What did we forget?" Start with the work of others, like a permit |
| They are linked in a logical order | `make` names the rows that wait for nothing and that nothing waits for |
| Somebody does each one | `make` names the rows without `by` |
| Each one has a length | `make` names the rows without `takes`. More than three months? Look if it's really two tasks |
| The links lead from the start to the end | Follow the arrows with the people who do the work |
| The longest chain is true | Ask them: "Is this really what decides the end?" |
| The room is reasonable | `late` says how late a row can be. Much room often means that a link is missing |
| Somebody looked at the risks | Not here. Ask what is most often late, and try it with `late` |
| It is kept up to date | `S change`, with the real dates as soon as they are known |
| The first plan is kept | Keep the old file. `S compare OLD NEW` says what has moved |

## What it can't do

No costs, no workload, no chances and no holidays. It doesn't see that one person has two tasks at the same time. A plan
that decides about much money or safety needs a real planning tool and somebody who knows it.
