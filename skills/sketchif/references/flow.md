# Processes

A process shows who does what, in which order, and where people have to decide. You write no new steps for it. It lays
some runs on top of each other: the same steps are one box, and where the runs part, the script draws the question.
The symbols are the basic ones of BPMN 2.0.2, the usual language for this.

## When to take one

- "Who does what?", "how does an order go through?", "who has to say yes?", and more than one way through it.
- Two to eight runs of the same thing, and two or more roles.
- Only one way? A run in lanes says the same with less: `S export FILE svg --view lanes`.
- What asks what, inside of software? That's the map and its steps.

## Ask for the ways

Look in their files first. Ask only what is still open, at most three in one message:

1. "What happens when all goes well, from the first step to the last?" That's the first run.
2. "Where can it go another way? Who decides there, and what's the question?" Each other way is a run of its own.
3. "Does something come back, and to which step?"
4. "What goes on at the same time, and what waits for all of it?"
5. "Who does each step: a person or a system? Who isn't in your company?"

## The data

```json
"parts": {
  "buyer": { "name": "Customer", "is": "person", "outside": true },
  "shop":  { "name": "Web shop", "facts": { "Owner": ["Sales", "you said"] } },
  "clerk": { "name": "Credit clerk", "is": "person", "facts": { "Owner": ["Finance", "you said"] } }
},
"links": { "buyer > shop": "order", "clerk > shop": "decision", "clerk > buyer": "question" },
"runs": {
  "paid":    { "name": "The order is paid", "steps": [
    { "on": "buyer > shop", "say": "The customer sends an order." },
    { "on": "clerk", "say": "The clerk checks the credit." },
    { "on": "clerk > shop", "say": "The clerk releases the order." } ] },
  "refused": { "name": "The order is refused", "steps": [
    { "on": "buyer > shop", "say": "The customer sends an order." },
    { "on": "clerk", "say": "The clerk checks the credit." },
    { "on": "clerk > shop", "say": "The clerk says no." } ] },
  "missing": { "name": "Something is missing", "steps": [
    { "on": "buyer > shop", "say": "The customer sends an order." },
    { "on": "clerk", "say": "The clerk checks the credit." },
    { "on": "clerk > buyer", "say": "The clerk asks for the rest." },
    { "on": "buyer > shop", "say": "The customer sends the rest." },
    { "on": "clerk", "say": "The clerk checks the credit." } ] }
},
"processes": {
  "order": {
    "name": "From order to money",
    "runs": ["paid", "refused", "missing"],
    "asks": { "clerk": { "say": "Is the credit fine?",
                         "ways": { "paid": "yes", "refused": "no", "missing": "something is missing" } } }
  }
}
```

| Field | Meaning |
| --- | --- |
| `name` | From where to where: "From order to money". It stands below the title, where the map has the `question`. So a draft says there that it is one |
| `runs` | The runs, the usual one first. Its way is the thick line |
| `asks` | The question for each part where runs part: a sentence, or `say` with `ways` |
| `ways` | A short name for the way of a run. Without it, the way has the name of the run |

- **The same step** has the same `on` and the same words in `say`. Copy it from run to run, letter by letter. One other
  word makes another box, and then the runs part too early.
- **Who does it** begins the sentence, because the box stands in the lane of the one who does it: "The clerk says no", and
  not "The customer hears a no". `references/data.md` says which part of `on` that is.
- **A way back** ends with the step that it comes back to, written once more. The script draws a loop, and the
  other runs say what happens after it.
- **Two questions at one part?** The second one is `"clerk #2"`, in the order of the steps.
- **A question** has a question mark, and the names of its ways answer it: "yes", "no", "over 500 euros".
- **What is a lane?** A fact that parts share, like an owner, or else their group. Give each role one. Two roles in one group share
  its lane. When nothing is shared, each part has a lane of its own.

## What the script draws

| Symbol | It comes from |
| --- | --- |
| Lane | The owner or the group |
| A frame of its own, with dashed arrows | A part with `outside` that does a step of its own. The arrow is a message |
| Thin and thick circle | Where a run begins, and where it ends |
| Box with a person or with a gear | A step of a part with `"is": "person"`, or of any other part |
| X | The runs part here, and only one way goes on |
| + | `together`: all ways begin, and later all of them are there |
| Box with a small + | The step goes into a smaller drawing. A double-click opens it |
| Jar | A part with `"is": "store"`, below the step that reads or writes it |

`S export FILE svg --view process` saves it, and `--run ID` takes another process. On the page, Run follows one run
through the process, and "What if this stops?" says at each step which runs stop there.

`make` and `check` measure it like the map. "Nobody said what is asked" means that a question is missing:
ask the user. "A message goes from ... without a step at each end" means that somebody outside decides or waits with
no step for it: add "The shop reads the answer".

## What is left out

- `"wait": "first"` has no symbol in the basic set. The drawing says "The first one is enough" in words.
- Timers, errors, sub-processes that are open, and every other symbol of BPMN. Say in the step what happens: "after 14 days".
- Nothing here runs in a workflow engine, and there is no BPMN file. It's a drawing for people.
- More than five ways at one question. Ask two questions, one after the other.

Guide: Business Process Model and Notation 2.0.2, Object Management Group, table 2.1, the "Descriptive" elements. A tool
may choose its colours, and it may not change the shapes.
