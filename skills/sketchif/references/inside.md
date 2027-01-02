# A drawing inside a part

A part can hold a smaller drawing. People go inside with a double-click, or when a run comes there.
Use it when one box has steps of its own that answer the question.

## How deep

Any depth works. You recommend one, and the user decides. First follow the question down: in which box is it answered,
and in which box inside that one? Count the levels on the longest way, and stop where the answer is.

| Levels inside | Recommend it when |
| --- | --- |
| 0 | About 25 parts or fewer show the answer on one map. Going in and out of a small drawing costs more than it hides |
| 1 or 2 | One box, or one box in it, has steps of its own that matter. This is the usual case |
| 3 | The answer is really down there. People keep three to five things in mind at once, and the way down is already four: the big drawing and three levels |
| 4 or more | The thing itself has these levels and the readers know them, or they look things up and don't follow a story. Say that they'll need the small maps to find the way. Offer the other choice too: two levels, and a page of its own for the deep part |

The number of things in mind comes from research on memory (N. Cowan, 2001). That each level counts as one of them is our
rule of thumb, so say "I recommend" and not "people can't".

Then ask, in the same message as your other questions (`references/ask.md`): the number, the boxes on the way, and one reason.
"I recommend two levels inside: Payment, and the risk check in it. Your question is answered there, and people still
remember the way. Two, or deeper?" They named a depth, or no box needs a drawing inside? Don't ask. Their depth counts,
also when you'd pick another one: say why in one line, and draw theirs.

Above an inner drawing, the page shows a small map of each drawing around it, with the box that people went into and the step
where its run waits. A press on a map goes straight there.

## The data

```json
{
  "parts": {
    "api": "API server",
    "sched": { "name": "Scheduler", "inside": "scheduler" }
  },
  "links": { "api > sched": { "name": "new Pods", "enters": "queue" } },
  "runs": { "deploy": { "name": "Start a Pod", "steps": [
    { "on": "api > sched", "say": "The scheduler sees the Pod." },
    { "on": "sched", "run": "place", "say": "It finds a node.",
      "without": { "sched": "stop: the Pod waits" } }
  ] } },
  "inner": {
    "scheduler": {
      "title": "Inside the scheduler",
      "parts": { "queue": "Queue", "filter": "Filter" },
      "links": { "queue > filter": "next Pod" },
      "runs": { "place": { "name": "Find a node", "steps": [
        { "on": "queue > filter", "say": "The next Pod goes to the filters." }
      ] } }
    }
  }
}
```

| Field | Where | Meaning |
| --- | --- | --- |
| `inner` | on top | All smaller drawings, also those inside another one. Each has its own ids, or is a file name like `"scheduler.json"`, which is then copied in |
| `inside` | a part | Which one it holds. Two parts can hold the same one |
| `run` | a step on that part | Which run inside this step is. Without it, the first one |
| `enters`, `leaves` | a link | The door: the part inside where the arrow really ends or begins |
| `inside` | on top | What a run does there: `"ask"` (the default), `"always"` or `"pass"`. Or `"go"` or `"pass"` for single places, with one of the first three as `"*"` for the others: `{ "*": "ask", "sched": "go", "sched/filter": "pass" }`. Without `"*"`, the page asks once at each other box and remembers |

Every run that comes to such a part needs a step on the part itself, or else it never goes inside.
Leave out `takes` there: the step takes as long as the steps inside, when each of them has a time. `look`, `looks`, `language`, `audience`, `times`,
`speed`, `inside`, `inner` and `format` stand once, on top of the file. The script refuses them in a smaller drawing.

A stop goes through all levels. When the run inside stops, the step around it stops too, but not when its
own `without` says `go on`. Then that text counts.

Everywhere else, a place is a path: `without FILE sched/filter`, `show FILE sched/filter`,
`export FILE svg --inside sched`. In a change, write the way down:
`{"inner": {"scheduler": {"parts": {"filter": {"name": "Filters"}}}}}`.
