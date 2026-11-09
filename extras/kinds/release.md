# The way of a change until it runs

For builds, releases and rollouts: from a commit, or from a decision, to the version that users have.

**The question:** "When is my change live?" or "How do we get back when it's bad?"

## Parts

- **The place of truth:** the branch, the tag or the config from which everything follows.
- **What builds and tests it.** One box is enough, when its jobs stop together.
- **What keeps the result:** a registry, a store for apps. `is: store`.
- **What changes the running system.** A person, a script, or a tool that compares and corrects.
- **Where it runs:** one part for each stage that users can tell apart, like "10 % of the users".
- **Whoever can say stop:** a person, a test, or an alarm.

Good facts: "Who may start it", and "How to go back".

## Runs

1. **A normal change goes live.** From the push to the first user who has it, with real times.
2. **It's bad, and you go back.** From the first sign to the old version. It often takes another way than the
   first run, and that's worth seeing.
3. **Somebody changes the running system by hand.** Does anything notice?

Jobs of a build that go at the same time are `together`, and the wait is for `all`. The build file says it.

## What if it stops?

- **The builder:** can you still release something urgent, and who may do that?
- **The registry:** does the running version survive a restart when it can't load itself again?
- **The tool that rolls out, in the middle of its work:** are there two versions now?

## View

**Steps** for "when is it live?", because every row has its time. The map shows who may touch what.

## Usual mistakes

- Everything ends at "deploy". The run ends when a user has the change, and somebody has seen that it works.
- A box for each job of the build file. Readers don't stop jobs, they stop at the build.
- No way back, because "we never needed it".
- Database changes are missing. They're often the reason why going back doesn't work.

## Done when

A new colleague can say after one minute how a bad version goes away again, and who does it.
