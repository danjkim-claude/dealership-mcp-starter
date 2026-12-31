"""Lab 1: a bare connection. Claude writes the SQL, and nothing checks it."""
import psycopg
from mcp.server.mcpserver import MCPServer

from db import connect, run_one

mcp = MCPServer("dealership", log_level="WARNING")


@mcp.tool()
def list_tables() -> dict:
    """List the tables and their columns. The practice data ends January 4, 2027. Treat today as January 5, 2027."""
    with connect("READER_URL") as conn:
        rows = conn.execute(
            "select table_name, string_agg(column_name, ', ' order by ordinal_position) as columns "
            "from information_schema.columns where table_schema = 'raw' group by 1 order by 1").fetchall()
    return {"schema": "raw", "tables": rows}


@mcp.tool()
def run_sql(sql: str) -> dict:
    """Run a read-only SQL query."""
    try:
        with connect("READER_URL") as conn:
            return run_one(conn, sql)
    except psycopg.Error as e:
        return {"error": str(e)}


if __name__ == "__main__":
    mcp.run()
