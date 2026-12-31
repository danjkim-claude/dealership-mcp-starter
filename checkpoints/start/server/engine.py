"""Turns a catalog entry into a query. Claude names the metric. This file writes the SQL.

You do not need to change this file in the labs. Read compile_query() once: it is the whole idea.
"""
import re
from datetime import date, timedelta
from pathlib import Path

import yaml
from mcp.server.mcpserver.exceptions import ToolError

FIELDS = ["name", "meaning", "grain", "breakdowns", "status", "owner", "test"]
STATUSES = ["agreed", "working", "proposed", "refused"]
CATALOG = Path(__file__).with_name("catalog.yaml")


class Refusal(Exception):
    """The server will not answer, and says why."""


class CatalogProblem(ToolError, ValueError):
    """catalog.yaml cannot be used. Claude is shown the message."""


def load():
    """Read the catalog fresh each time, so an edit counts on the next question."""
    try:
        catalog = yaml.safe_load(CATALOG.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        raise CatalogProblem("There is no server/catalog.yaml yet. That is Lab 2.") from None
    except (yaml.YAMLError, UnicodeDecodeError) as e:
        raise CatalogProblem(f"server/catalog.yaml could not be read. {e}") from None
    try:
        return check(catalog)
    except (AttributeError, KeyError, TypeError) as e:
        raise CatalogProblem(f"server/catalog.yaml is not laid out like take-home/catalog-template.yaml. Look at: {e}") from None


def check(catalog):
    if not isinstance(catalog, dict) or not catalog.get("metrics") or not catalog.get("schema"):
        raise CatalogProblem("server/catalog.yaml needs a schema line and at least one entry under metrics.")
    for key, m in catalog["metrics"].items():
        if m.get("status") not in STATUSES:
            raise CatalogProblem(f"{key}: status must be one of {', '.join(STATUSES)}")
        needed = ["name", "reason"] if m["status"] == "refused" else FIELDS + ["from", "value", "date"]
        missing = [f for f in needed if f not in m]
        if missing:
            raise CatalogProblem(f"{key}: missing {', '.join(missing)}")
        if m["status"] != "refused" and not {"period", "equals"} <= set(m["test"]):
            raise CatalogProblem(f"{key}: test needs a period and a known number, like {{period: 2026-12, equals: 592}}")
    return catalog


def find(catalog, metric):
    if metric not in catalog["metrics"]:
        raise Refusal(f"There is no metric called {metric}. Defined: {', '.join(catalog['metrics'])}.")
    m = catalog["metrics"][metric]
    if m["status"] == "refused":
        raise Refusal(m["reason"])
    return m


def next_month(d):
    return (d.replace(day=28) + timedelta(days=4)).replace(day=1)


def dates(period, today):
    """A period name becomes a first day and the day after the last day."""
    first = today.replace(day=1)
    if period == "yesterday":
        return today - timedelta(days=1), today
    if period == "month_to_date":
        return first, today
    if period == "last_month":
        return (first - timedelta(days=1)).replace(day=1), first
    if period == "year_to_date":
        return today.replace(month=1, day=1), today
    if re.fullmatch(r"20\d\d-(0[1-9]|1[0-2])", period):
        start = date.fromisoformat(period + "-01")
        if start >= today:
            raise Refusal(f"{period} has not started yet.")
        return start, min(next_month(start), today)
    raise Refusal("Period must be yesterday, month_to_date, last_month, year_to_date or a month like 2026-11.")


def year_before(d):
    return d.replace(year=d.year - 1, day=28) if (d.month, d.day) == (2, 29) else d.replace(year=d.year - 1)


def compile_query(catalog, m, start, end, by=(), stores=None):
    """Catalog entry in, SQL and its values out.

    The pieces of SQL come from the catalog file. Anything a caller sent is either checked
    against the catalog's list or passed as a value. It never becomes SQL.
    """
    schema = catalog["schema"]
    allowed = {"store": "s.store_name", **{k: v for k, v in m["breakdowns"].items() if k != "store"}}
    for b in by:
        if b not in m["breakdowns"]:
            raise Refusal(f"{m['name']} cannot be broken down by {b}. Allowed: {', '.join(m['breakdowns'])}.")
    piece = lambda text: str(text).replace("%", "%%")
    columns = "".join(f"{piece(allowed[b])} as {b}, " for b in by)
    sql = (f"select {columns}{piece(m['value'])} as value\n"
           f"from {schema}.{m['from']} t join {schema}.stores s on s.store_id = t.store_id\n"
           f"where t.{m['date']} >= %s and t.{m['date']} < %s")
    values = [start, end]
    if m.get("only"):
        sql += f"\n  and ({piece(m['only'])})"
    if stores:
        sql += "\n  and s.store_name = any(%s)"
        values.append(list(stores))
    if by:
        places = ", ".join(str(i + 1) for i in range(len(by)))
        sql += f"\ngroup by {places}\norder by {places}"
    return sql, values


def selling_days(catalog, start, end):
    closed = catalog.get("closed", {})
    n = 0
    while start < end:
        n += start.strftime("%A") not in closed.get("weekdays", []) and f"{start:%m-%d}" not in closed.get("dates", [])
        start += timedelta(days=1)
    return n


def goal_rows(conn, catalog, m, start, end, by, stores):
    """The goal for the days that have passed, so a month that just started is compared fairly."""
    if "goal" not in m:
        raise Refusal(f"{m['name']} has no goal in the catalog.")
    if any(b != "store" for b in by):
        raise Refusal("Goals are set by store only.")
    sql = (f"select s.store_name as store, t.month, t.goal from {catalog['schema']}.goals t "
           f"join {catalog['schema']}.stores s on s.store_id = t.store_id "
           f"where t.goal_name = %s and t.month >= %s and t.month < %s")
    out = {}
    for r in conn.execute(sql, (m["goal"], start.replace(day=1), end)):
        if stores and r["store"] not in stores:
            continue
        lo, hi = max(start, r["month"]), min(end, next_month(r["month"]))
        share = selling_days(catalog, lo, hi) / selling_days(catalog, r["month"], next_month(r["month"]))
        key = r["store"] if by else ""
        out[key] = out.get(key, 0) + r["goal"] * share
    return out


def number(v):
    return None if v is None else int(v) if v == int(v) else round(float(v), 2)


def answer(conn, metric, period, by=(), stores=None, compare=""):
    """Run one metric. Returns the numbers with everything needed to judge them."""
    catalog = load()
    m = find(catalog, metric)
    if compare not in ("", "goal", "last_year"):
        raise Refusal("Compare must be goal or last_year.")
    known = [r["store_name"] for r in conn.execute(f"select store_name from {catalog['schema']}.stores order by 1")]
    for s in stores or []:
        if s not in known:
            raise Refusal(f"{s} is not a store you can see. Stores you can see: {', '.join(known) or 'none'}.")
    info = conn.execute(f"select today, data_from from {catalog['schema']}.sandbox_info").fetchone()
    start, end = dates(period, info["today"])
    if (year_before(start) if compare == "last_year" else start) < info["data_from"]:
        raise Refusal(f"The data starts on {info['data_from']}, so that period is not covered.")

    def ask(a, b, split):
        sql, values = compile_query(catalog, m, a, b, split, stores)
        return conn.execute(sql, values).fetchall()

    rows = ask(start, end, by)
    keyed = lambda r: tuple(r[b] for b in by)
    before = {}
    goals = goal_rows(conn, catalog, m, start, end, by, stores) if compare == "goal" else {}
    if compare == "last_year":
        before = {keyed(r): r["value"] for r in ask(year_before(start), year_before(end), by)}
    if compare == "goal" and by:                    # a store with nothing sold still has a goal
        seen = {r["store"] for r in rows}
        rows += [{"store": s, "value": 0} for s in goals if s not in seen]

    out = []
    for r in rows:
        row = {**{b: r[b] for b in by}, "value": number(r["value"])}
        if compare == "goal":
            goal = goals.get(r["store"] if by else "", 0)
            row["goal_to_date"] = round(goal, 1)
            row["percent_of_goal"] = round(100 * float(r["value"] or 0) / goal) if goal else None
        if compare == "last_year":
            old = before.get(keyed(r))
            row["last_year"] = number(old)
            row["percent_change"] = round(100 * (float(r["value"] or 0) / float(old) - 1)) if old else None
        out.append(row)
    result = {"metric": metric, "name": m["name"], "meaning": m["meaning"], "status": m["status"],
              "owner": m["owner"], "from": str(start), "through": str(end - timedelta(days=1)),
              "stores_included": list(stores) if stores else known, "rows": out}
    if by:
        result["total"] = number(ask(start, end, ())[0]["value"])
    return result


def run_tests(conn):
    """Check every metric in the catalog against its known number."""
    results = []
    for key, m in load()["metrics"].items():
        if m["status"] == "refused":
            continue
        got = answer(conn, key, str(m["test"]["period"]))["rows"][0]["value"]
        want = m["test"]["equals"]
        results.append((key, want, got, got is not None and abs(float(got) - float(want)) < 0.01))
    return results
