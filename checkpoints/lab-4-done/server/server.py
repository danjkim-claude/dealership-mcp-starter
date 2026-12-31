"""Lab 4: the finished server. Catalog, rights, audit log, limits and a backlog."""
import sys

import psycopg
from mcp.server.mcpserver import MCPServer
from psycopg.types.json import Jsonb

import engine
from db import connect, run_one
from signin import who

mcp = MCPServer("dealership", log_level="WARNING")


def scope_of(conn):
    """What this person may see. The database decides. Every tool that returns data calls this."""
    scope = conn.execute("select * from gov.my_scope()").fetchone()
    if not scope:
        raise engine.Refusal(f"'{who() or 'nobody'}' is not set up to use this server.")
    return scope


def check_metric(scope, metric):
    m = engine.load()["metrics"].get(metric, {})
    if m.get("needs") == "payroll" and not scope["sees_payroll"]:
        raise engine.Refusal(f"{m['name']} is limited to people with payroll access. Your role is {scope['role']}.")


def check_limit(conn, scope):
    if conn.execute("select gov.questions_today() as n").fetchone()["n"] >= scope["daily_limit"]:
        raise engine.Refusal(f"You have reached your limit of {scope['daily_limit']} questions today.")


def logged(tool, question, detail, work):
    """Do the work, write one audit row, then answer. If the row cannot be written, nobody gets the answer."""
    try:
        result, outcome = work(), "answered"
    except engine.Refusal as e:
        result, outcome = {"refused": str(e)}, "refused"
    except (psycopg.Error, ValueError) as e:
        result, outcome = {"error": str(e)}, "error"
    reason = result.get("refused") or result.get("error")
    if tool == "no_definition_fits" and outcome == "answered":
        outcome = "no_definition"
    try:
        with connect("APP_URL", person=who(), write=True) as conn:
            conn.execute("select gov.log_question(%s, %s, %s, %s, %s, %s)",
                         (tool, question, Jsonb(detail), outcome, reason, len(result.get("rows", []))))
    except psycopg.Error as e:
        print(f"audit log: {e}", file=sys.stderr)
        return {"error": "The audit log could not be written, so no answer was given. Tell whoever runs this server."}
    return result


@mcp.tool()
def list_metrics() -> dict:
    """Start here for any question about the dealership's numbers. Lists every defined metric with its
    meaning, status and breakdowns. Some are marked refused, with the reason to give the person."""
    keep = ["name", "meaning", "status", "reason", "needs"]
    return {key: {**{f: m[f] for f in keep if f in m}, "breakdowns": list(m.get("breakdowns", {}))}
            for key, m in engine.load()["metrics"].items()}


@mcp.tool()
def describe_metric(metric: str) -> dict:
    """The full definition of one metric: what counts, what does not, who owns it and what it can be compared with."""
    m = engine.load()["metrics"].get(metric)
    return m or {"refused": f"There is no metric called {metric}. Call list_metrics."}


@mcp.tool()
def query_metric(question: str, metric: str, period: str, by: list[str] = [], stores: list[str] = [],
                 compare: str = "") -> dict:
    """Get the number for one defined metric. Covers only the stores the signed-in person may see.
    If they ask for a metric that is marked refused, call this anyway so the refusal is logged. One with "needs" is
    limited to some people: call it, and the server decides.

    question: what the person asked, in their words. It goes in the audit log.
    metric: a key from list_metrics.
    period: yesterday, month_to_date, last_month, year_to_date, or a month like 2026-11.
        For "last month" always send last_month, never a month you worked out yourself. This server keeps its own
        date: today is January 5, 2027 here, so last_month is December 2026, whatever your own clock says.
    by: breakdowns listed for that metric, for example ["store"].
    stores: store names to limit to. Leave empty for all the person can see.
    compare: "goal" or "last_year". Leave empty for neither.

    Always give the status with the number: agreed is signed off, working is in use but not signed off,
    proposed is a first draft. Always say which stores are included. It may not be the whole group.
    If the answer is "refused", pass on the reason and stop.
    """
    def work():
        with connect("APP_URL", person=who()) as conn:
            scope = scope_of(conn)
            check_limit(conn, scope)
            check_metric(scope, metric)
            return engine.answer(conn, metric, period, by, stores, compare)

    return logged("query_metric", question,
                  {"metric": metric, "period": period, "by": by, "stores": stores, "compare": compare}, work)


@mcp.tool()
def no_definition_fits(question: str, what_is_missing: str) -> dict:
    """Use this when no metric answers the question. It adds the question to the list of definitions to
    build next. Then tell the person it is not defined yet. Do not offer a nearby number as the answer.

    question: what the person asked, in their words.
    what_is_missing: the definition that would answer it.
    """
    def work():
        with connect("APP_URL", person=who(), write=True) as conn:
            check_limit(conn, scope_of(conn))
            conn.execute("select gov.add_to_backlog(%s, %s)", (question, what_is_missing))
        return {"logged": "Added to the list of definitions to build. There is no number to give yet."}

    return logged("no_definition_fits", question, {"missing": what_is_missing}, work)


@mcp.tool()
def run_sql(question: str, sql: str) -> dict:
    """Read-only SQL on the secure schema, for the few people allowed to use it. Only when no metric fits.
    Tell the person the number came from hand-written SQL and not from an agreed definition.
    Views: secure.stores, deals, repair_orders, leads, appointments, expenses, goals. Columns are in information_schema.
    In deals, sale_class is 1 retail, 2 lease, 3 wholesale, 4 dealer trade, deal_status U means unwound, and stock_type
    is N new, U used. Unless asked otherwise, count sale_class 1 and 2 that are not unwound.

    question: what the person asked, in their words. It goes in the audit log with the SQL.
    """
    def work():
        with connect("APP_URL", person=who()) as conn:
            scope = scope_of(conn)
            check_limit(conn, scope)
            if not scope["can_use_sql"]:
                raise engine.Refusal("You can ask catalog questions. SQL is limited to a few group leaders.")
        # Their own login. The database knows them by it, whatever the SQL says.
        with connect("LEADER_URL") as conn:
            if scope_of(conn)["person"] != who():
                raise engine.Refusal("This SQL login belongs to someone else.")
            return {"from": "hand-written SQL, not an agreed definition", **run_one(conn, sql)}

    return logged("run_sql", question, {"sql": sql}, work)


if __name__ == "__main__":
    mcp.run()
