# Pointing this at your own database

You need your data in a database you can query first. This repository does not build that.

**What stays the same:** the catalog layout, the tools, the audit log, the tests and the order you do things in.

**What changes**

| Part | Practice version | At your group |
|---|---|---|
| Database | Postgres | Works as it is on Postgres, including Supabase and Neon. On Snowflake, SQL Server or BigQuery, `server/db.py`, the date values in `server/engine.py` and the files in `sql/` need changing. |
| Tables | `raw.deals` and so on, each with `store_id` | Build a view per table with these columns, or edit the catalog |
| "Today" | fixed at January 5, 2027, in `sandbox_info` | a view that returns today's date and the first day of your data |
| Sign-in | a setting, in `server/signin.py` | your identity provider |
| Where it runs | your laptop | a server your managers cannot log in to |
| Spend cap | `statement_timeout` | the same, plus a resource monitor on Snowflake |

**A sensible order**

1. Week 1: agree five definitions with your controller. Write them in the catalog template.
2. Week 2: get the read-only login and the secure views from IT.
3. Weeks 3 and 4: pilot with two or three leaders. Read the backlog every week.
4. Week 5: widen it, once the go-live test passes.

Do not put real passwords in a file you share or commit. Do not run the practice version of sign-in with real data.
