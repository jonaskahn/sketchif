# The data

One JSON object. Every table uses ids as keys, so a change can be very small.

```json
{
  "format": 1,
  "title": "Online shop",
  "question": "Can a customer still order when something breaks?",
  "show": "Owner",
  "times": "logs of last week",
  "groups": { "own": "Our network" },
  "parts": {
    "app": "Customer app",
    "api": { "name": "Shop API", "kind": "service", "in": "own",
             "facts": { "Owner": ["Shop team", "README.md"], "Runs on": [] } },
    "db":  { "name": "Orders", "kind": "SQL database", "is": "store", "in": "own" }
  },
  "links": {
    "app > api": "HTTPS",
    "api > db": { "name": "SQL", "facts": { "Port": ["5432", "docker-compose.yml"] } }
  },
  "runs": {
    "order": {
      "name": "A customer orders",
      "steps": [
        { "on": "app > api", "say": "The customer sends the order.", "takes": "60 ms" },
        { "on": "api > db", "say": "The API saves it.", "takes": "20 ms",
          "without": { "db": "stop: the customer sees an error" } },
        { "on": "app < api", "say": "The app says thank you." }
      ]
    }
  }
}
```

Only a name? Write the text alone, like `"app": "Customer app"`.

## Parts

| Field | Meaning |
| --- | --- |
| `name`, `kind` | Free words. The kind is what it is: "SQL database", "team", "paper form" |
| `is` | What it does here: `work` (the default), `screen` is what people see, `door` lets things in, `queue` passes things on, `store` keeps things, `person` is people |
| `outside` | `true` when somebody else controls it. The border is dashed |
| `in` | The group around it. A group can be `in` another group |
| `icon` | The name of a product or of a line icon, like `"harbor-pay"` |
| `icons` | Other icons that fit, like `["card", "coin"]`. People can choose one on the page |
| `facts` | `"Name": ["value", "source"]`. `[]` means not known. A source in a file has its line, like `"README.md:12"` |

`"show": "Owner"` on top puts that fact on every box, so people see it without a press.
Pick the one that answers the question best. A gap says so, like "Owner not known".

`"shape": "tall"` on top makes a narrow drawing, for a phone or a document. `export` can do
the same with `--tall`, and the page stays as it is.

Ids use a-z, 0-9, `-` and `_`. Never change an id, because people save links to it.

## Links

The key is `"from > to"`. A second link between the same parts is `"from > to #2"`.
Keep the name to one to three words.

| Field | Meaning |
| --- | --- |
| `name` | What goes in: "order", "HTTPS" |
| `answer` | What comes back: "paid", "a list of names". The arrow then has a small head at its start |
| `waits` | `false` when the sender doesn't wait, as with an email or an event. The arrow is then dashed |

No `answer`, and no step that walks back? Then the arrow says that nothing comes back. So write
the answer wherever there is one.

## Runs

| Field | Meaning |
| --- | --- |
| `on` | A link, `"a > b"`. Its answer, `"a < b"`. Or one part, `"b"`, when something happens inside it |
| `say` | One short sentence |
| `takes` | The real time: `40 ms`, `1.5 s`, `3 min`, `2 h`, `2 days`, `1 week`, `1 month` |
| `without` | For each part: `"stop"`, `"stop: why"` or `"go on: what is different"` |
| `seconds` | How long this step stays on the screen |

`without` is about parts that the step needs. The part that begins the run needs no answer.

The first run is the main one. The map always shows it, as a thick line with the step
numbers. So put the run that answers the question first.

On the run itself: `seconds` for the whole run, `start` is `click` (default) or `auto`,
and `repeat` is `true` or `false`.

### Several ways at the same time

Things that really go together get one entry with several ways, in the place of a step:

```json
"steps": [
  { "on": "app > node", "say": "The app searches." },
  { "together": [
      { "on": "node > shard1", "say": "Shard 1 looks." },
      [ { "on": "node > shard2", "say": "Shard 2 looks." },
        { "on": "shard2 > disk", "say": "It reads its disk." } ]
    ] },
  { "on": "app < node", "say": "The app gets one list." }
]
```

| Entry | Meaning |
| --- | --- |
| `"together": [way, way]` | They go at the same time, each with its own point. A way is one step, or a list of steps |
| `"wait": "all"` | The next step begins when all ways are there. This is the default |
| `"wait": "first"` | The first one is enough, as with a cache and a database that race. The others stop |
| `"in turn": [way, way]` | One way after the other. The first point waits for the last one |

Two to eight ways, and a way can't split again. Every way has to come to the part where the next step
begins, or go back to it with an answer. The steps get the numbers 2a, 2b and 3a: the same number means the same
time. A run can also begin with several ways. Real times count once: the longest way, or the first one.

Only write `together` when the code or a person says so, like `Promise.all`, a parallel job or two teams.
Steps that you don't know about stand one after the other.

### More about runs

The script may say that "the run hasn't been there yet". That's fine when a step begins at something
that waits there from the start, like a settings file. Or else a step is missing.

In a change, `steps` is one list: send all of it, also the steps that stay the same.

A lane is a fact that parts share, like an owner, or else their group. The first part of `on`
does the step.

`"times"` on top says where the real times come from, like `"logs of last week"`, `"you said"` or
`"made up"`. The page then says it too. Never leave a made-up time without these words.

Steps with their own `seconds` keep them. The others share the rest of the total, and a
step that is slow in real life stays longer. No automatic step is shorter than two seconds.

`"speed"` on top is `slow`, `medium` (the default), `fast`, `faster` or `fastest`. People can change it on
the page under Timing. With `seconds` in the data, the page opens with those.

## A drawing inside a part

A part can hold a smaller drawing. People go inside with a double-click, or when a run comes there.
Use it when one box has steps of its own that answer the question. Two levels inside are the most.
More than that is a page of its own.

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
| `inside` | on top | What a run does there: `"ask"` (the default), `"always"`, `"pass"`, or settings for single places, with `"*"` for the others: `{ "*": "always", "sched/filter": "pass" }`. Without `"*"`, the page asks once at each other box and remembers |

Every run that comes to such a part needs a step on the part itself, or else it never goes inside.
Leave out `takes` there: the step takes as long as the steps inside. `look`, `times` and `audience`
stand once, on top.

A stop goes through all levels. When the run inside stops, the step around it stops too, but not when its
own `without` says `go on`. Then that text counts.

Everywhere else, a place is a path: `without FILE sched/filter`, `show FILE sched/filter`,
`export FILE svg --inside sched`. In a change, write the way down:
`{"inner": {"scheduler": {"parts": {"filter": {"name": "Filters"}}}}}`.

## Who sees it, and where

```json
"audience": { "who": "deciders", "where": "room" }
```

| Field | Values |
| --- | --- |
| `who` | `makers` (the default) build it. `deciders` and `new` get the names alone until they go close |
| `where` | `desk` (the default), `room` with a projector, `call` with a shared screen, `wall` in a dark room, `sun` on a phone outside, or `print` |

The page then makes colours, lines and words strong enough for that place. People can change
both on the page.

## Places

The script writes `places` and `sizes`. Leave them alone. When a user wants a box somewhere, write
`"places": { "api": [240, 120, "you"] }`. The script then never moves that box.
