# A drawing inside a part

A part can hold a smaller drawing. People go inside with a double-click, or when a run comes there.
Use it when one box has steps of its own that answer the question. Two levels inside are the most.
More than that is a page of its own.

Above an inner drawing, the page shows a small map of each drawing around it, with the box that people went into and the step
where its run waits. A press on a map goes straight there.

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
