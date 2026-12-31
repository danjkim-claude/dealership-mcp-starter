"""Lab 2: Claude picks a definition. The server writes the SQL."""
import psycopg
from mcp.server.mcpserver import MCPServer

import engine
from db import connect

mcp = MCPServer("dealership", log_level="WARNING")


@mcp.tool()
def list_metrics() -> dict:
    """Start here for any question about the dealership's numbers. Lists every defined metric with its
    meaning, status and breakdowns. Some are marked refused, with the reason to give the person."""
    keep = ["name", "meaning", "status", "reason"]
    return {key: {**{f: m[f] for f in keep if f in m}, "breakdowns": list(m.get("breakdowns", {}))}
            for key, m in engine.load()["metrics"].items()}


@mcp.tool()
def describe_metric(metric: str) -> dict:
    """The full definition of one metric: what counts, what does not, who owns it and what it can be compared with."""
    m = engine.load()["metrics"].get(metric)
    return m or {"refused": f"There is no metric called {metric}. Call list_metrics."}


@mcp.tool()
def query_metric(metric: str, period: str, by: list[str] = [], stores: list[str] = [], compare: str = "") -> dict:
    """Get the number for one defined metric.

    metric: a key from list_metrics.
    period: yesterday, month_to_date, last_month, year_to_date, or a month like 2026-11.
        For "last month" always send last_month, never a month you worked out yourself. This server keeps its own
        date: today is January 5, 2027 here, so last_month is December 2026, whatever your own clock says.
    by: breakdowns listed for that metric, for example ["store"].
    stores: store names to limit to. Leave empty for all.
    compare: "goal" or "last_year". Leave empty for neither.

    Always give the status with the number: agreed is signed off, working is in use but not signed off,
    proposed is a first draft. If the answer is "refused", pass on the reason and stop.
    """
    try:
        with connect("READER_URL") as conn:
            return engine.answer(conn, metric, period, by, stores, compare)
    except engine.Refusal as e:
        return {"refused": str(e)}
    except psycopg.Error as e:
        return {"error": str(e)}


if __name__ == "__main__":
    mcp.run()
