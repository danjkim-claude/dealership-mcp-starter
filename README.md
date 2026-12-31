# Build your own dealership MCP: starter repository

Everything you need for the two sessions on January 5, 2027. The dealership data is invented. The group, the stores and the people do not exist.

## Before you arrive (about 30 minutes)

You need a laptop you can install software on, Mac (macOS 13 or newer) or PC (Windows 10 or newer). If it is a locked company laptop, ask IT now.

You also need a paid Claude plan, Pro or higher. The free plan does not include Claude Code.

**1. uv.** Install this first, because its installer also lets your terminal find Claude Code. It runs the Python in this repository and installs Python for you if you do not have it.

Mac:

    curl -LsSf https://astral.sh/uv/install.sh | sh

Windows, in PowerShell:

    powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"

Close the terminal and open a new one. Check: `uv --version` prints a version number.

**2. Claude Code, installed and signed in.** Already have it? Run `claude update` (if you installed it with Homebrew, run `brew upgrade claude-code`). You need version 2.1.314 or newer.

Mac:

    curl -fsSL https://claude.ai/install.sh | bash

Windows, in PowerShell:

    irm https://claude.ai/install.ps1 | iex

Check: `claude --version` prints a version number. If it is not found, close the terminal, open a new one and try again. Then run `claude` once and sign in.

**3. This repository on your laptop.** Clone it, or use the green Code button, then Download ZIP. Open a terminal in the folder that has `lab.py` in it. A ZIP can unpack as a folder inside a folder, so go in one more if you do not see it.

**4. Your practice database login.** You are sent a file called `seat-NN.env`. Save it in this folder and rename it to `.env`, with the dot and nothing after it. Windows can add a hidden `.txt`, so rename it in the terminal, with your own number in place of `NN`. This works on Mac and in PowerShell:

    mv seat-NN.env .env

Then run:

    uv run lab.py check

It prints `connected`. You are ready. The first run takes a minute while it installs.

If a check does not pass, reply to the email your login came in.

Also bring the column headings of one report you build by hand today. Headings only, with no names and no numbers.

## The two folders you work in

| Start Claude in | To | What it can do |
|---|---|---|
| this folder | build the server | read and change the files here |
| `ask/` | ask questions, as a manager would | use the dealership tools and save a report |

Keep them in two terminals. In `ask/`, Claude is blocked from the terminal and from the files you build with, so an answer has to come through your server.

After you change `server/server.py`, restart Claude in `ask/`. Changes to `catalog.yaml` count on the next question.

## The labs

| Session | Lab | Guide | Checkpoint |
|---|---|---|---|
| 1 | Connect | [labs/lab-1-connect.md](labs/lab-1-connect.md) | `lab-1-done` |
| 1 | Define the metrics | [labs/lab-2-define.md](labs/lab-2-define.md) | `lab-2-done` |
| 1 | Your first report | [labs/first-report.md](labs/first-report.md) | `session-1-done` |
| 2 | User rights | [labs/lab-3-rights.md](labs/lab-3-rights.md) | `lab-3-done` |
| 2 | Audit, limits and golden questions | [labs/lab-4-audit.md](labs/lab-4-audit.md) | `lab-4-done` |

Stuck, or behind? Load the checkpoint and carry on. Your own files are backed up first, and your database goes back to match:

    uv run lab.py checkpoint lab-2-done

## Commands

Run these from this folder, not from `ask/`. `uv run lab.py` on its own lists them all. The ones you use most:

    uv run lab.py test 2                 check your work for a lab
    uv run lab.py signin casey.morgan    choose who is asking (from Lab 3)
    uv run lab.py usage                  read your own audit log (from Lab 4)

## To take home

`take-home/` has the catalog template, the rights checklist, the go-live test, the note for your IT lead, the questions for your DMS and CRM vendors, and how to point this at your own database.

The practice database is switched off after the event. The server, the catalog and the checkpoints are yours to keep.
