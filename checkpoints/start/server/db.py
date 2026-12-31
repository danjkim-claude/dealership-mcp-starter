"""Database connections. Every query the server runs goes through connect()."""
import os
from contextlib import contextmanager
from pathlib import Path

import psycopg
from mcp.server.mcpserver.exceptions import ToolError
from psycopg.rows import dict_row

ROOT = Path(__file__).resolve().parent.parent


class SettingProblem(ToolError):
    """Something is wrong with .env. Claude is shown the message."""


def setting(name):
    """Read a value from the environment, or from .env."""
    if os.environ.get(name):
        return os.environ[name]
    env = ROOT / ".env"
    if env.exists():
        try:
            text = env.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError:
            raise SettingProblem(".env was saved in a format this cannot read. Copy your seat file again and rename the copy to .env.") from None
        for line in text.splitlines():
            if line.strip().startswith(name + "="):
                return line.split("=", 1)[1].strip().strip("\"'")
    wrong = [f.name for f in [ROOT / ".env.txt", *sorted(ROOT.glob("seat-*.env*"))] if f.exists()]
    hint = f" You have {wrong[0]} here. Rename it to exactly .env" if wrong and not env.exists() else ""
    raise SettingProblem(f"{name} is missing. Save your seat file as .env in {ROOT}.{hint}")


@contextmanager
def connect(login, person=None, write=False):
    """Open a connection as one of the logins in .env.

    person is stamped on the session, for this transaction only. The secure views read it (Lab 3).
    """
    with psycopg.connect(setting(login), connect_timeout=20, row_factory=dict_row) as conn:
        if not write:
            conn.execute("set transaction read only")
        if person:
            conn.execute("select set_config('app.person', %s, true)", (person,))
        yield conn


def run_one(conn, sql, limit=200):
    """Run a single statement and return at most `limit` rows.

    prepare=True makes the database reject two statements sent as one.
    """
    cur = conn.execute(sql, prepare=True)
    rows = cur.fetchmany(limit + 1) if cur.description else []
    return {"rows": rows[:limit], "cut_off": len(rows) > limit}
