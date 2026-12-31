# Lab 2: Define the metrics (45 minutes)

Claude stops writing SQL. It picks a definition, and the server writes the query.

## What the codes mean

Nobody wrote this down in the database. Somebody at your group knows the same thing about yours.

| Column in `raw.deals` | Codes |
|---|---|
| `sale_class` | 1 retail, 2 lease, 3 wholesale, 4 dealer trade |
| `deal_status` | F finalized, U unwound |
| `stock_type` | N new, U used |

In `raw.repair_orders`, `pay_type` is C customer, W warranty, I internal. In `raw.appointments`, `status` is A arrived, N no-show, C canceled, S scheduled.

## 1. Define a sale (15 min)

Read `compile_query` in `server/engine.py` first. It turns a catalog entry into a query, and it is already written. You write the catalog.

In your build terminal, tell Claude what a sale is in your own words. For example:

> Create server/catalog.yaml with one metric, retail_sales. Copy the layout of take-home/catalog-template.yaml. A sale is a retail or lease deal that was not unwound. Wholesale and dealer trades do not count. The date is the contract date. It can be broken down by store, by new_or_used and by sale_or_lease. The goal is called units. The owner is the controller and the status is agreed. The known number is 592 for 2026-12, from the sales board.

Read what it wrote. Would your controller agree with the `meaning` line?

## 2. Swap the tools (10 min)

> In server/server.py, replace list_tables and run_sql with three tools: list_metrics, describe_metric(metric) and query_metric(metric, period, by, stores, compare). Use engine.load() and engine.answer(), on the READER_URL login. by and stores are lists and default to empty. compare defaults to an empty string. When engine.Refusal is raised, return {"refused": the reason}. In the tool descriptions, tell Claude to treat today as January 5, 2027 whatever its own clock says, to send last_month for last month, to start with list_metrics, to give the status with every number, and to pass on a refusal and stop.

Restart Claude in `ask/` and ask how many cars we sold last month again. It should say 592 for everyone in the room. Total gross comes in step 4.

## 3. Add a refusal (10 min)

Most leads since mid-June 2026 have no source. A count by source would look fine and be wrong.

> Add leads_by_source to the catalog with the status refused. The reason is that most leads since mid-June 2026 have no source recorded.

In `ask/`:

> Which lead source brought in the most leads last month?

You should get the reason and no number.

    uv run lab.py test 2

## 4. Add your own (10 min)

Add one metric from sales, service or finance. Tables you can use: `deals`, `repair_orders`, `leads`, `appointments`, `payroll`, `expenses`.

For example:

> Add a metric called repair_orders to the catalog. It counts closed repair orders of every pay type and leaves out voided tickets. The date is the closed date. It can be broken down by store and by pay_type. The goal is called repair_orders. The owner is the fixed operations director and the status is working. The known number is 2224 for 2026-12.

Each one needs a known number, worked out a second way and not from the metric itself. These are right for December 2026. Use the key exactly as shown, because later labs look for it:

| Key | What it is | Number |
|---|---|---|
| `total_gross` | Front plus back gross on the same deals as `retail_sales`, leases included | $2,012,898.78 |
| `repair_orders` | Closed repair orders, not voided | 2,224 |
| `customer_pay_sales` | Customer-pay labor plus parts, not voided | $622,663.31 |
| `leads` | Every lead, by created date | 2,070 |
| `appointments_shown` | Status A, by appointment date (not created date) | 524 |
| `expenses` | Store expenses | $738,697.92 |
| `payroll_total` | Gross pay, by pay month | $982,891.09 |

Add one, or ask for the whole table in one prompt. Then run the test again. It checks every known number:

    uv run lab.py test 2

The report in the next block uses `total_gross`, `repair_orders`, `customer_pay_sales` and `appointments_shown`. If time is short, load the checkpoint and you have them all.

**Checkpoint:** `lab-2-done`
