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

Claude first asks if you trust this folder. The answer starts on **No**, so move to yes before you press Enter. Then approve the `dealership` server. Type `/mcp` and check that it is connected before you ask anything.

If the `add` command gives an error on Windows, copy `.mcp.json` from `checkpoints/lab-1-done/ask/` into `ask/`.

## 3. Ask (10 min)

> How many cars did we sell last month?

> What was our total gross last month?

Before January 5, say "in December 2026" instead of "last month". Then compare both with the board the sales managers keep:

    uv run lab.py board

Ask Claude to show the SQL it wrote, and find out why the numbers differ. Compare with your neighbor.

Cars sold:

- **592** is right. The stronger models often get it by guessing what the `sale_class` codes mean from the prices. Nothing in the database confirms the guess, and your neighbor may not have made it.
- **849** left out the unwound deals but counted wholesale and dealer trades.
- **867** counts every deal with a sale or lease deal type. Wholesale and dealer trades carry the same type as a retail sale.

Total gross should be $2,012,899:

- **About $1,956,000** is the usual answer, even from a Claude that counted the cars correctly. It includes wholesale and dealer trades, which lost about $56,000. It looks reasonable and nothing warns you.
- **About $2,014,000** counted everything, unwound deals too. It is close by luck.

That is the problem with a bare connection. It can be right on one question and wrong on the next, and both answers sound just as sure.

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
