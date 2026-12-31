# Lab 4: Audit, limits and the backlog (30 minutes)

## 1. Log every question (10 min)

> Copy checkpoints/lab-4-done/sql/04_audit.sql into sql/, explain it to me in plain words, and apply it with lab.py.

The server can add a row through a function. It cannot read, change or delete the log.

> Update server.py so every query_metric and run_sql call writes one row with gov.log_question, whether it was answered, refused or failed. Add a first argument called question to both tools, for what the person asked in their own words. Use a separate connection on APP_URL with write=True, even for run_sql, and Jsonb for the detail, with the metric under the key metric. If the row cannot be written, return an error and no answer.

## 2. Set a limit (5 min)

> Before each question, compare gov.questions_today() with the person's daily_limit. Refuse when they reach it.

Set a low limit for Casey and sign in as Casey:

    uv run lab.py limit casey.morgan 1
    uv run lab.py signin casey.morgan

Restart Claude in `ask/` and ask two questions: how many cars did we sell last month, then how many repair orders did we close last month. The first is answered and the second is refused. Every question logged today counts, tests included, so if you already ran test 4 the first is refused too. The day starts over at midnight GMT.

**Set it back before you go on.** Later tests fail if you forget:

    uv run lab.py limit casey.morgan 200

## 3. Catch what is missing (5 min)

> Add a tool called no_definition_fits(question, what_is_missing). It calls gov.add_to_backlog and writes an audit row with the outcome no_definition. Tell Claude to use it when no metric fits, and not to offer a nearby number instead.

    uv run lab.py test 4

Restart Claude in `ask/` and ask for something you never defined:

> What is our CSI score?

It lands on the backlog you read next. Test rows are cleared from the backlog, so without this step it is empty.

## 4. Read your own log (10 min)

    uv run lab.py usage

- Who is asking? Most of these rows are from tests. That is why you read usage by person before you call it adoption.
- What is on the backlog? That is what to define next.
- When was the last question? At home, send yourself an alert when a weekday goes by with none. A broken server looks the same as nobody using it.

**Checkpoint:** `lab-4-done`

---

# Golden questions: is it ready for the store? (15 minutes)

`golden-questions.yaml` has ten questions with known answers. This asks each one through Claude and your real server, then marks it from the audit log and the answer:

    uv run lab.py golden

It takes a few minutes and uses your Claude plan. While it runs, add a question about the metric you wrote. It counts the next time you run it.

| Mark | What happened | What to fix |
|---|---|---|
| pass | right definition, right number | |
| wrong definition | a real number for a different question | the `meaning` line, or the tool description |
| wrong number | right definition, wrong number in the answer | read the answer Claude gave |
| missing | no definition was used | add the metric, or word it the way people ask |
| refused wrongly | it should have answered | the person's rights, or the entry |
| answered wrongly | it should have refused | stop and fix it before anything else |

If a question marked `rights: yes` fails, do not release. Do not average it into a score.

---

# The go-live check (10 minutes)

    uv run lab.py golive

One question, two people, different rows, both in the audit log. Show your neighbor. This is the test to run before anyone at your group uses it.
