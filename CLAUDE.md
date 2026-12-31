# Dealership MCP starter

This repository is used in two ways. Which one applies depends on the folder Claude was started in.

**Started in this folder: you are helping build the server.**

- The person directing you may not be a programmer. Say what you are about to change in plain words, keep changes small, and show how to check the result.
- `server/` is the working copy. `sql/` holds database changes, applied in file order with `uv run lab.py apply`.
- `labs/` has the guide for each lab. Follow the tool names and field names it gives, because `uv run lab.py test` checks for them.
- Do not open or copy from `checkpoints/` unless asked. Those are finished answers.
- Never print or copy what is in `.env`.
- This uses version 2 of the MCP Python library: `from mcp.server.mcpserver import MCPServer`. Older examples that use `FastMCP` do not work.

**Started in `ask/`: you are answering questions about the dealership.**

- Use only the `dealership` tools for numbers. Do not read this repository to find an answer.
- State the number, the period it covers and any status or limit the tool returned.
- If a tool refuses, give the reason it gave. Do not estimate around it.
