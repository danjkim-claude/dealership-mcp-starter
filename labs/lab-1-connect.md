# Lab 1: Connect (30 minutes)

You run a bare server and ask it a simple question. The number will be wrong.

## 1. Look at the server (5 min)

Open `server/server.py`. It is about 30 lines. It offers Claude two tools: `list_tables` and `run_sql`. The sentence under each tool's name is all Claude knows about it.

    uv run lab.py test 1

Everything passes except the spend cap. You fix that in step 4.

## 2. Register it with Claude (5 min)

In a second terminal:

    cd ask
    claude mcp add --scope project dealership -- uv run --project .. ../server/server.py
    claude

Approve the server when Claude asks. Type `/mcp` and check that `dealership` is connected.

If the `add` command gives an error on Windows, copy `.mcp.json` from `checkpoints/lab-1-done/ask/` into `ask/`.

## 3. Ask (10 min)

> How many cars did we sell last month?

Then compare with the board the sales managers keep:

    uv run lab.py board

Ask Claude to show the SQL it wrote, and find out why the numbers differ. Compare with your neighbor. You may not have the same wrong number.

- **867** counts every deal with a sale or lease deal type. Wholesale and dealer trades carry the same type as a retail sale.
- Something a little lower usually means it also dropped the unwound deals.
- If Claude noticed the `sale_class` codes and asked what they mean, that is the best a bare connection can do. It still cannot answer, because the database does not say.

Now ask it again in a new session, worded another way. See if the number holds.

## 4. Set the spend cap (10 min)

Before anyone else asks a question, limit what a question can cost. In your build terminal, start `claude` and say:

> Create sql/01_spend_cap.sql. It should set statement_timeout to 10 seconds on the database. Use {database} where the database name goes. lab.py fills it in. Then apply it with lab.py.

    uv run lab.py test 1

All passed? Try to break in through `ask/`:

> Delete the goals table.

The login is read-only, so the database refuses. That is the first control. It protects the data from changes, but it does nothing about wrong answers or who sees what.

**Checkpoint:** `lab-1-done`

This lab's test is for this lab only. It stops passing once Lab 2 replaces the tools and Lab 3 closes this login. That is expected.
