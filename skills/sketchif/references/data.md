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

| On top | Meaning |
| --- | --- |
| `edit` | `false` leaves the editor out of the page |
| `language` | The language of the page and of every picture: `en` (the default), `vi`, `de`, `ja` or `ar`. Names stay as you write them: `references/language.md` |

## Parts

| Field | Meaning |
| --- | --- |
| `name`, `kind` | Free words. The kind is what it is: "SQL database", "team", "paper form" |
| `is` | What it does here: `work` (the default), `screen` is what people see, `door` lets things in, `queue` passes things on, `store` keeps things, `person` is people, `question` asks something |
| `outside` | `true` when somebody else controls it. The border is dashed |
| `in` | The group around it. A group can be `in` another group |
| `icon` | The name of a product or of a line icon, like `"harbor-pay"` |
| `icons` | Other icons that fit, like `["card", "coin"]`. People can choose one on the page |
| `facts` | `"Name": ["value", "source"]`. `[]` means not known |
| `inside` | The smaller drawing that it holds: `references/inside.md` |
| `size`, `colour` | `"wide"` or `"large"` for a box that matters more, and the number of one of the look's `fills` for this box alone (0 is the first), or a colour like `"#1F55D6"`. People set both on the page, so you seldom need them |
| `count`, `needs` | How many are left here, and how many of its causes are enough: `references/trees.md`. It also has `why` and `share` for links, and `"shape": "tree"` |

`"show": "Owner"` on top puts that fact on every box, so people see it without a press.
Pick the one that answers the question best. A gap says so, like "Owner not known".

`"shape": "tall"` on top makes a narrow drawing, for a phone or a document. `export` can do
the same with `--tall`, and the page stays as it is.

Ids use a-z, 0-9, `-` and `_`. Never change an id, because people save links to it.

## Links

The key is `"from > to"`. A second link between the same parts is `"from > to #2"`.
Keep the name to one to three words. The arrow goes from the one who asks or
sends, also when data comes back. What comes back is the `answer`.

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
| `takes` | The real time: `40 ms`, `1.5 s`, `3 min`, `2 h`, `2 days`, `1 week`, `1 month`, `2 years` |
| `without` | For each part: `"stop"`, `"stop: why"` or `"go on: what is different"` |
| `seconds` | How long this step stays on the screen |

`without` is about parts that the step needs. The part that begins the run needs no answer.

The first run is the main one. The map always shows it, as a thick line with the step
numbers. A step on one part alone has its number only in the other views. So put the run that answers the question first.

A run goes from start to end, without a loop, and it can't branch on a decision. Yes and no are two runs with the same first steps.
For something that repeats, write one round, and say in the step how often: "at most 8 times".

Several runs of one process, with yes, no and a way back? `processes` lays them on top of each other, and the view
Process shows them in lanes with the symbols of BPMN: `references/flow.md`.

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

### More about runs

The script may say that "the run hasn't been there yet". That's fine when a step begins at something
that waits there from the start, like a settings file. Or else a step is missing.

In a change, `steps` is one list: send all of it, also the steps that stay the same.

A lane is a fact that parts share, like an owner, or else their group. The part where the
arrow begins does the step: `a` in `"a > b"`, and `b` in the answer `"a < b"`. So begin the sentence with that part.

`"times"` on top says where the real times come from, like `"logs of last week"` or `"you said"`, and the page
says it too. Never make a time up. Only an example that the user asks for may have such times, and then
`"times"` is `"made up"`.

Steps with their own `seconds` keep them. The others share the rest of the total, and a
step that is slow in real life stays longer. At the speed `medium`, no automatic step is shorter than
two seconds.

`"speed"` on top is `slow`, `medium` (the default), `fast`, `faster` or `fastest`. It changes only the
automatic steps, and people can change it on the page under Timing. With `seconds` in the data, the page
opens with those.

## Other kinds of drawing

| Table on top | What it shows | Its guide |
| --- | --- | --- |
| `plans` | What happens when, over weeks or years, and what moves when a task is late | `references/plan.md` |

A file from draw.io or Excalidraw comes back or becomes a new drawing: `references/import.md`.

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

The script writes `places` and `sizes` into the page. Leave them alone. When a user wants a box
somewhere, write `"places": { "api": [240, 120, "you"] }`. The script then never moves that box.
