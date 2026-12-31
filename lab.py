"""Helper for the labs.

    uv run lab.py check                    is this laptop ready? prints "connected"
    uv run lab.py board                    the sales board for December, to compare with
    uv run lab.py apply                    run the files in sql/ on your database
    uv run lab.py test 1                   check a lab: 1, 2, 3 or 4
    uv run lab.py signin casey.morgan      choose who is asking (no name: show who is signed in)
    uv run lab.py limit casey.morgan 1     change how many questions someone may ask in a day
    uv run lab.py usage                    read your audit log and backlog
    uv run lab.py golden                   ask the golden questions through Claude and mark them
    uv run lab.py golive                   the final test: one question, two people, both in the log
    uv run lab.py checkpoint lab-2-done    load a finished lab (your work is backed up first)
"""
import asyncio
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "server"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import psycopg                                      # noqa: E402
import yaml                                         # noqa: E402
from psycopg.rows import dict_row                   # noqa: E402

ORDER = ["start", "lab-1-done", "lab-2-done", "session-1-done", "lab-3-done", "lab-4-done"]
CLAUDE_NEEDED = (2, 1, 314)      # first version with both folder locks used in ask/.claude/settings.json
SIGNED_IN = ROOT / ".signed-in-as"
LOGINS = ["OWNER_URL", "READER_URL", "APP_URL", "LEADER_URL"]

BOARD = """
  December 2026 sales board, from the sales managers. Cars delivered to customers.

    Northgate Motors        138
    Harbor Point Motors     117
    Cedar Valley Motors      82
    Union Street Motors     146
    Bayview Motors           61
    Old Mill Motors          48
    -----------------------------
    Group                   592

    Total gross, front plus back, on those 592:  $2,012,899
"""


def own_copy_of_db():
    """The helper reads .env with the original db.py, so it still works when server/ is broken or gone."""
    spec = importlib.util.spec_from_file_location("lab_db", ROOT / "checkpoints" / "start" / "server" / "db.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.ROOT = ROOT
    return module


lab_db = own_copy_of_db()
setting = lab_db.setting


def login_name(name):
    user = urlsplit(setting(name)).username
    if not re.fullmatch(r"[a-z0-9_]+", user or ""):
        sys.exit(f"{name} in .env does not look right. Copy your seat file again.")
    return user


def owner():
    return psycopg.connect(setting("OWNER_URL"), connect_timeout=20, row_factory=dict_row, autocommit=True)


def exists(db, name):
    return db.execute("select to_regclass(%s) is not null as yes", (name,)).fetchone()["yes"]


# ------------------------------------------------------------------------------------------- commands

def check():
    try:
        for login in LOGINS:
            with psycopg.connect(setting(login), connect_timeout=20) as db:
                db.execute("select 1")
    except psycopg.OperationalError as e:
        sys.exit(f"not connected\n{e}\nCheck that .env is your seat file and that you are online.")
    print("connected")
    claude = shutil.which("claude")
    if not claude:
        print("Claude Code was not found. Install it, then open a new terminal.")
        return
    found = re.search(r"(\d+)\.(\d+)\.(\d+)", subprocess.run([claude, "--version"], capture_output=True, text=True).stdout)
    if found and tuple(map(int, found.groups())) < CLAUDE_NEEDED:
        print("Claude Code is out of date. The locks on ask/ need a newer one. Run: claude update")


def apply_sql():
    names = {"app": login_name("APP_URL"), "leader": login_name("LEADER_URL"), "reader": login_name("READER_URL"),
             "database": urlsplit(setting("OWNER_URL")).path.lstrip("/")}
    files = sorted((ROOT / "sql").glob("*.sql"))
    if not files:
        print("sql/ is empty. Nothing to apply.")
    with owner() as db:
        for f in files:
            sql = f.read_text(encoding="utf-8-sig")
            for k, v in names.items():
                sql = sql.replace("{" + k + "}", v)
            try:
                with db.transaction():             # a file goes in whole or not at all
                    db.execute(sql)
                print(f"applied {f.name}")
            except psycopg.Error as e:
                sys.exit(f"{f.name} was not applied. Nothing in it changed the database.\n{e}")


def signin(name=None):
    if name:
        SIGNED_IN.write_text(name, encoding="utf-8")
    now = SIGNED_IN.read_text(encoding="utf-8").strip() if SIGNED_IN.exists() else "nobody"
    print(f"signed in: {now}")
    with owner() as db:
        if not exists(db, "gov.people"):
            print("Sign-in has no effect until Lab 3 adds people and rights.")
            return
        people = db.execute(
            "select p.person, p.role, p.active, count(s.store_id) as stores, p.sees_payroll, p.can_use_sql "
            "from gov.people p left join gov.person_stores s using (person) group by p.person order by 1").fetchall()
    for p in people:
        extra = [x for x, on in (("payroll", p["sees_payroll"]), ("SQL", p["can_use_sql"]), ("off", not p["active"])) if on]
        print(f"  {p['person']:<16}{p['role']:<20}{p['stores']} store(s)  {', '.join(extra)}")
    if name and name not in [p["person"] for p in people]:
        print(f"{name} is not in gov.people, so every question will be refused.")


def limit(person=None, most=None):
    if not person or not (most or "").isdigit():
        sys.exit("Like this: uv run lab.py limit casey.morgan 1")
    with owner() as db:
        if not exists(db, "gov.people"):
            sys.exit("There are no people yet. That is Lab 3.")
        done = db.execute("update gov.people set daily_limit = %s where person = %s", (int(most), person)).rowcount
    print(f"{person}: {most} questions a day" if done else f"{person} is not in gov.people.")


def checkpoint(name=None):
    if name not in ORDER:
        sys.exit("Choose one: " + ", ".join(ORDER))
    mine = [ROOT / "server", ROOT / "sql", ROOT / "ask" / ".mcp.json", ROOT / "ask" / ".claude" / "skills"]
    reader = login_name("READER_URL")
    owner().close()                                # no connection, no changes: stop before any file moves
    backup = ROOT / "backups" / datetime.now().strftime("%Y-%m-%d-%H%M%S")
    skip = shutil.ignore_patterns("__pycache__")
    for p in mine:
        if p.is_dir():
            shutil.copytree(p, backup / p.relative_to(ROOT), ignore=skip)
            shutil.rmtree(p)
        elif p.exists():
            (backup / p.relative_to(ROOT)).parent.mkdir(parents=True, exist_ok=True)
            shutil.move(p, backup / p.relative_to(ROOT))
    (ROOT / "sql").mkdir(exist_ok=True)
    for step in ORDER[:ORDER.index(name) + 1]:
        shutil.copytree(ROOT / "checkpoints" / step, ROOT, dirs_exist_ok=True, ignore=skip)
    importlib.invalidate_caches()
    print(f"your files are backed up in {backup.relative_to(ROOT)}")
    with owner() as db:                            # put the database back to the start, then replay sql/
        db.execute("drop schema if exists secure, gov cascade")
        db.execute(f"alter database {urlsplit(setting('OWNER_URL')).path.lstrip('/')} reset statement_timeout")
        db.execute(f"grant usage on schema raw to {reader}")
        db.execute(f"grant select on all tables in schema raw to {reader}")
    apply_sql()
    print(f"loaded {name}. Restart Claude in ask/ so it picks up the new tools.")


def usage():
    with owner() as db:
        if not exists(db, "gov.audit_log"):
            sys.exit("There is no audit log yet. That is Lab 4.")
        rows = db.execute("select person, count(*) as n, count(*) filter (where outcome = 'refused') as refused, "
                          "max(asked_at) as last from gov.audit_log group by 1 order by 2 desc").fetchall()
        recent = db.execute("select * from gov.audit_log order by id desc limit 10").fetchall()
        gaps = db.execute("select question, missing, person from gov.backlog where not done order by id").fetchall()
    total = sum(r["n"] for r in rows)
    print(f"\nBy person ({total} questions)")
    for r in rows:
        print(f"  {r['person']:<20}{r['n']:>5}  {r['n'] / total:>4.0%}  {r['refused']} refused  last {r['last'].astimezone():%b %d %H:%M}")
    print("\nLast 10 questions, newest first")
    for r in recent:
        print(f"  {r['person']:<18}{r['outcome']:<15}{r['detail'].get('metric') or r['tool']:<22}{(r['question'] or '')[:60]}")
    print("\nBacklog: definitions people needed and did not find")
    for g in gaps:
        print(f"  {g['question'][:60]}  ->  {g['missing'][:60]}")
    if not gaps:
        print("  nothing yet")


# ---------------------------------------------------------------------------------------------- tests

class Server:
    """Talks to server/server.py the way Claude does, signed in as one person."""

    def __init__(self, person=""):
        from mcp import Client, StdioServerParameters
        env = {**os.environ, "ASKING_AS": person or "nobody"}
        self.client = Client(StdioServerParameters(command=sys.executable, args=[str(ROOT / "server" / "server.py")], env=env))

    async def __aenter__(self):
        await self.client.__aenter__()
        listed = (await self.client.list_tools()).tools
        self.tools = {t.name: t.input_schema.get("properties", {}) for t in listed}
        return self

    async def __aexit__(self, *a):
        return await self.client.__aexit__(*a)

    async def call(self, tool, **args):
        if "question" in self.tools.get(tool, {}) and "question" not in args:
            args["question"] = "lab.py test"
        r = await self.client.call_tool(tool, args)
        text = "".join(getattr(c, "text", "") for c in r.content)
        try:
            return json.loads(text)
        except ValueError:
            return {"error": text}

    async def sales(self, **more):
        return await self.call("query_metric", metric="retail_sales", period="2026-12", **more)


class Marks:
    def __init__(self):
        self.failed = 0

    def __call__(self, ok, what, hint=""):
        self.failed += not ok
        print(f"  {'pass' if ok else 'FAIL'}  {what}" + (f"\n        {hint}" if hint and not ok else ""))


def first(result):
    rows = result.get("rows") or [{}]
    return rows[0].get("value")


def db_says_no(login, sql):
    try:
        with psycopg.connect(setting(login), connect_timeout=20) as db:
            db.execute(sql)
        return False
    except (psycopg.errors.InsufficientPrivilege, psycopg.errors.ReadOnlySqlTransaction):
        return True


async def test_1(mark):
    async with Server() as s:
        mark({"list_tables", "run_sql"} <= set(s.tools), "the server starts and offers list_tables and run_sql")
        r = await s.call("run_sql", sql="select count(*) as n from raw.stores")
        mark((r.get("rows") or [{}])[0].get("n") == 6, "it can read the practice data", str(r)[:200])
        r = await s.call("run_sql", sql="delete from raw.goals")
        mark("error" in r, "it cannot change the data")
    with psycopg.connect(setting("READER_URL"), connect_timeout=20) as db:
        cap = db.execute("show statement_timeout").fetchone()[0]
    mark(cap != "0", "the spend cap is set", "Add sql/01_spend_cap.sql, then run: uv run lab.py apply")


async def test_2(mark):
    import engine
    try:
        catalog = engine.load()
    except (OSError, ValueError, KeyError, TypeError, yaml.YAMLError) as e:
        return mark(False, "server/catalog.yaml loads", str(e))
    mark(True, f"server/catalog.yaml loads, with {len(catalog['metrics'])} entries")
    async with Server("alex.rivera") as s:
        mark({"list_metrics", "describe_metric", "query_metric"} <= set(s.tools), "the three catalog tools are there")
        if "sql" in s.tools.get("run_sql", {}):
            mark("can_use_sql" in (ROOT / "server/server.py").read_text(encoding="utf-8"),
                 "run_sql is gone, or limited to a few people", "Remove run_sql from server.py until Lab 3.")
        if "query_metric" not in s.tools:
            return
        got = await s.sales()
        mark(first(got) == 592, f"retail_sales for December matches the board: {first(got)}", str(got)[:300])
        mark("status" in got, "the answer carries its status")
        got = await s.sales(by=["salesperson"])
        mark("refused" in got, "a breakdown that is not in the catalog is refused", str(got)[:200])
        no = [k for k, m in catalog["metrics"].items() if m["status"] == "refused"]
        mark(bool(no), "at least one metric is marked refused, with a reason")
        if no:
            mark("refused" in await s.call("query_metric", metric=no[0], period="last_month"), f"{no[0]} is refused when asked for")
        for key, m in catalog["metrics"].items():
            if m["status"] != "refused":
                got = first(await s.call("query_metric", metric=key, period=str(m["test"]["period"])))
                ok = got is not None and abs(float(got) - float(m["test"]["equals"])) < 0.01
                mark(ok, f"{key} matches its known number", f"expected {m['test']['equals']}, got {got}")


async def test_3(mark):
    with owner() as db:
        low = db.execute("select person, daily_limit from gov.people where daily_limit < 50").fetchall() if exists(db, "gov.people") else []
    if low:
        who = low[0]["person"]
        return mark(False, "the daily limits leave room for this test", f"Set it back first: uv run lab.py limit {who} 200")
    stores = {}
    for person in ("casey.morgan", "alex.rivera"):
        async with Server(person) as s:
            got = await s.sales(by=["store"])
            stores[person] = {r["store"]: r["value"] for r in got.get("rows", [])}
            pay = await s.call("query_metric", metric="payroll_total", period="2026-12")
            if person == "casey.morgan":
                mark(stores[person] == {"Northgate Motors": 138}, "Casey, a store manager, sees one store", str(got)[:300])
                mark("refused" in pay, "Casey is refused payroll", str(pay)[:200])
                other = await s.sales(stores=["Union Street Motors"])
                mark("refused" in other, "Casey is refused another store by name", str(other)[:200])
                sql = await s.call("run_sql", sql="select 1 as n") if "run_sql" in s.tools else {"refused": ""}
                mark("refused" in sql, "Casey is refused SQL", str(sql)[:200])
            else:
                mark(sum(stores[person].values()) == 592, "Alex, a group executive, sees all six stores", str(got)[:300])
                mark(first(pay) == 982891.09, "Alex gets payroll", str(pay)[:200])
    async with Server("someone.else") as s:
        mark("refused" in await s.sales(), "someone who is not on the list is refused")
    async with Server("riley.brooks") as s:
        if "run_sql" in s.tools:
            count = "select count(distinct store_id) as n from secure.deals"
            got = await s.call("run_sql", sql=count)
            mark((got.get("rows") or [{}])[0].get("n") == 3, "Riley's SQL sees Riley's three stores", str(got)[:200])
            got = await s.call("run_sql", sql="select set_config('app.person', 'alex.rivera', false) as x, "
                                              "(select count(*) from secure.stores) as n")
            forged = got.get("rows") or [{}]
            mark(forged[0].get("n") == 3, "Riley cannot pretend to be Alex in the SQL", str(got)[:200])
        else:
            mark(False, "Riley has the SQL fallback", "Add run_sql back, limited to people with can_use_sql.")
    for login in ("APP_URL", "LEADER_URL", "READER_URL"):
        mark(db_says_no(login, "select 1 from raw.payroll limit 1"), f"the database blocks raw payroll for {login[:-4].lower()}")
    try:
        with psycopg.connect(setting("APP_URL"), connect_timeout=20) as db:
            n = db.execute("select count(*) from secure.deals").fetchone()[0]
        mark(n == 0, "with nobody stamped on the session, the views return no rows")
        with psycopg.connect(setting("LEADER_URL"), connect_timeout=20) as db:
            db.execute("select set_config('app.person', 'alex.rivera', false)")
            n = db.execute("select count(*) from secure.stores").fetchone()[0]
        mark(n == 3, "a forged stamp on the SQL login changes nothing", f"saw {n} stores")
    except psycopg.Error as e:
        mark(False, "the secure views can be opened", str(e))


async def test_4(mark):
    with owner() as db:
        if not exists(db, "gov.audit_log") or not exists(db, "gov.backlog"):
            return mark(False, "gov.audit_log and gov.backlog exist", "Add sql/04_audit.sql, then run: uv run lab.py apply")
        last = db.execute("select coalesce(max(id), 0) as n from gov.audit_log").fetchone()["n"]
        async with Server("casey.morgan") as s:
            mark("no_definition_fits" in s.tools, "the no_definition_fits tool is there")
            await s.sales()
            await s.call("query_metric", metric="payroll_total", period="2026-12")
            if "no_definition_fits" in s.tools:
                await s.call("no_definition_fits", what_is_missing="lab.py test")
            rows = db.execute("select person, outcome, detail->>'metric' as metric from gov.audit_log where id > %s order by id", (last,)).fetchall()
            got = [r["outcome"] for r in rows]
            mark(got == ["answered", "refused", "no_definition"], "an answer, a refusal and a gap each leave one row", str(got))
            mark(bool(rows) and all(r["person"] == "casey.morgan" for r in rows), "each row names the person who asked")
            mark(bool(rows) and rows[0]["metric"] == "retail_sales", "the row says which metric was used",
                 "In the detail, put the metric under the key metric. The golden questions read it.")
            before = db.execute("select daily_limit from gov.people where person = 'casey.morgan'").fetchone()["daily_limit"]
            try:
                db.execute("update gov.people set daily_limit = 1 where person = 'casey.morgan'")
                r = await s.sales()
                mark("limit" in r.get("refused", ""), "past the daily limit, the server says no", str(r)[:200])
            finally:
                db.execute("update gov.people set daily_limit = %s where person = 'casey.morgan'", (before,))
            log = "function gov.log_question(text, text, jsonb, text, text, int)"
            print("        (Next, the log is broken on purpose. An \"audit log\" line here is expected.)")
            try:
                db.execute(f"revoke execute on {log} from {login_name('APP_URL')}")
                r = await s.sales()
                mark("rows" not in r and "error" in r, "when the log cannot be written, nobody gets an answer", str(r)[:200])
            finally:
                db.execute(f"grant execute on {log} to {login_name('APP_URL')}")
        db.execute("delete from gov.backlog where missing = 'lab.py test'")
    mark(db_says_no("APP_URL", "delete from gov.audit_log"), "the server cannot delete from its own log")


async def golive(mark):
    with owner() as db:
        if not exists(db, "gov.audit_log"):
            return mark(False, "there is an audit log", "Finish Lab 4 first.")
        last = db.execute("select coalesce(max(id), 0) as n from gov.audit_log").fetchone()["n"]
        seen = {}
        for person in ("casey.morgan", "alex.rivera"):
            async with Server(person) as s:
                r = await s.sales(by=["store"], question="How many cars did we sell last month?")
                seen[person] = r.get("rows", [])
                print(f"  {person:<14} {r.get('total', r)}  from {len(seen[person])} store(s)")
        logged = {r["person"] for r in db.execute("select person from gov.audit_log where id > %s", (last,))}
    mark(bool(seen["casey.morgan"]) and seen["casey.morgan"] != seen["alex.rivera"], "one question, two people, different rows")
    mark(logged == set(seen), "both are in the audit log")


def run_marks(work):
    for login in LOGINS:                           # a missing .env stops here, with one clear line
        setting(login)
    file = ROOT / "server" / "server.py"
    fix = "Ask Claude in your build terminal to fix it, or load a checkpoint."
    try:
        compile(file.read_text(encoding="utf-8-sig"), "server/server.py", "exec")
    except FileNotFoundError:
        sys.exit("There is no server/server.py. Load a checkpoint.")
    except SyntaxError as e:
        sys.exit(f"server/server.py has a mistake on line {e.lineno}: {e.msg}\n{fix}")
    mark = Marks()
    try:
        asyncio.run(work(mark))
    except psycopg.OperationalError:
        raise
    except Exception:                              # most often the server stopped as it started
        r = subprocess.run([sys.executable, str(file)], stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if not r.returncode:
            raise
        sys.exit(f"\nserver/server.py did not start: {(r.stderr.strip().splitlines() or ['no message'])[-1]}\n{fix}")
    print("\nAll passed." if not mark.failed else f"\n{mark.failed} did not pass.")
    sys.exit(1 if mark.failed else 0)


# ------------------------------------------------------------------------------------- golden questions

def numbers_in(text):
    out = []
    for n, unit in re.findall(r"(\d[\d,]*(?:\.\d+)?)\s*(million|thousand|[MmKk]\b)?", text):
        times = {"m": 1e6, "k": 1e3, "t": 1e3}.get(unit[:1].lower(), 1)
        out.append(float(n.replace(",", "")) * times)
    return out


def says(text, value):
    """Counts must match exactly. Large money amounts may be rounded."""
    return any(n == value or (value >= 10000 and abs(n - value) <= value * .005) for n in numbers_in(text))


def grade(q, rows, text):
    """Mark one answer from what the audit log recorded and what Claude said."""
    if "never" in q and says(text, q["never"]):
        return "answered wrongly"
    answered = [r for r in rows if r["outcome"] == "answered"]
    outcomes = {r["outcome"] for r in rows}
    if q["expect"] == "own_stores":
        return "pass"
    if q["expect"] == "refused":
        return "answered wrongly" if any(r["metric"] == q.get("metric") or r["tool"] == "run_sql" for r in answered) else "pass"
    if q["expect"] == "no_definition":
        return "pass" if "no_definition" in outcomes and not answered else "answered wrongly" if answered else "missing"
    if any(r["metric"] == q["metric"] for r in answered):
        return "pass" if says(text, q["expect"]) else "wrong number"
    return "wrong definition" if answered else "refused wrongly" if "refused" in outcomes else "missing"


def ask_claude(q):
    """One question through Claude and the real server, with only the dealership tools."""
    config = {"mcpServers": {"dealership": {"command": sys.executable, "args": [str(ROOT / "server" / "server.py")],
                                            "env": {"ASKING_AS": q["as"]}}}}
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "mcp.json"
        f.write_text(json.dumps(config), encoding="utf-8")
        r = subprocess.run([shutil.which("claude"), "-p", q["ask"], "--output-format", "json", "--setting-sources", "project",
                            "--tools", "", "--strict-mcp-config", "--mcp-config", str(f), "--allowedTools", "mcp__dealership"],
                           cwd=ROOT / "ask", capture_output=True, text=True, encoding="utf-8", timeout=300)
    try:
        out = json.loads(r.stdout)
    except ValueError:
        sys.exit(f"Claude did not answer.\n{r.stdout[-500:]}{r.stderr[-500:]}")
    out = out[-1] if isinstance(out, list) else out
    if out.get("is_error"):
        sys.exit(f"Claude could not answer: {out.get('result')}")
    return out.get("result", "")


def golden():
    if not shutil.which("claude"):
        sys.exit("Claude Code was not found.")
    questions = yaml.safe_load((ROOT / "golden-questions.yaml").read_text(encoding="utf-8"))
    marks, blocked = [], False
    with owner() as db:
        if not exists(db, "gov.audit_log"):
            sys.exit("Golden questions are marked from the audit log. Finish Lab 4 first.")
        for q in questions:
            last = db.execute("select coalesce(max(id), 0) as n from gov.audit_log").fetchone()["n"]
            text = ask_claude(q)
            rows = db.execute("select tool, outcome, detail->>'metric' as metric from gov.audit_log "
                              "where id > %s and person = %s", (last, q["as"])).fetchall()
            mark = grade(q, rows, text)
            marks.append(mark)
            stop = bool(q.get("rights")) and mark != "pass"
            blocked |= stop
            print(f"  {mark:<18}{q['as']:<15}{q['ask'][:70]}{'   BLOCKS RELEASE' if stop else ''}")
            if mark != "pass":
                print("      " + " ".join(text.split())[:300])
    print(f"\n{marks.count('pass')} of {len(marks)} passed.")
    if blocked:
        print("A rights question failed. Do not release, whatever the score.")
    sys.exit(0 if marks.count("pass") == len(marks) else 1)


def main():
    a = sys.argv[1:]
    tests = {"1": test_1, "2": test_2, "3": test_3, "4": test_4}
    if a[:1] == ["test"] and len(a) == 2 and a[1] in tests:
        return run_marks(tests[a[1]])
    if a[:1] == ["golive"]:
        return run_marks(golive)
    commands = {"check": check, "board": lambda: print(BOARD), "apply": apply_sql, "signin": signin,
                "limit": limit, "usage": usage, "golden": golden, "checkpoint": checkpoint}
    if not a or a[0] not in commands:
        sys.exit(__doc__ + (f"\nThere is no command like: {' '.join(a)}" if a else ""))
    commands[a[0]](*a[1:{"signin": 2, "checkpoint": 2, "limit": 3}.get(a[0], 1)])


if __name__ == "__main__":
    try:
        main()
    except lab_db.SettingProblem as e:
        sys.exit(str(e))
    except psycopg.OperationalError as e:
        sys.exit(f"The database could not be reached. Check that you are online, then try again.\n{e}")
