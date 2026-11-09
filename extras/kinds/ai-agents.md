# An AI agent and its tools

For a system where a model decides what happens next: an assistant, a support bot, several agents that
work together.

**The question:** "What can the agent do alone, and where does a person decide?" Readers want to know this
first. How clever the model is comes much later.

## Parts

- **Who asks:** the person, or the event that wakes the agent up. `is: person` or `door`.
- **The agent:** the code that runs the loop. The model is a part of its own, because it can be slow or
  gone while the code still works.
- **Each tool that changes something.** Tools that only read can be one part, like "Search tools".
- **Memory:** what the agent still knows tomorrow. `is: store`. What it forgets after the talk is no part.
- **The gate:** the person or the rule that says yes before something real happens.

A model or a tool from another company is `outside`. Good facts for a box: "May change" (nothing, a draft, real
data) or "Sees" (which data goes there). Put the first one on every box with `show`.

## Runs

1. **One normal request,** from the question to the answer, with one tool. This is the main run.
2. **A request that needs a yes.** It stops at the gate, and a person decides.
3. **A request that goes wrong:** the tool gives an error, or the model asks for a tool that isn't there.

A run has no loops. Draw one round, and say in the step how many there can be: "It asks the model again, at
most 8 times." Nobody knows the limit? That's a good question for the owner.

```json
{ "on": "agent > model", "say": "The agent asks what to do next.", "takes": "2 s",
  "without": { "model": "stop: the person sees an error" } }
```

Tools that really start together are `together`. Look in the code first, because most agents call them one by one.

## What if it stops?

- **The model:** is there a second one, a retry, or only an error?
- **One tool:** does the agent say so, or does it make up an answer?
- **The memory:** does it go on without it, and does the person notice?
- **The gate:** nobody says yes. Does it wait, give up, or go on alone? The last one belongs on the page.

## View

**Steps** for one request. **Lanes** when a person has to decide, with a lane for people, one for the agent and
one for other companies. The map answers "what can it reach?"

## Usual mistakes

- One box "AI" for everything. Then nobody sees what can stop, or where the data goes.
- An arrow from the model to a tool. The model only asks for it. The agent's code calls the tool.
- Prompts, scores and model settings on the map. They're facts of a part, or they stay away.
- "It checks the answer", with no step that does it.

## Done when

A reader can point at every part that changes real data, and at the person or the rule in front of it.
