---
name: morning-report
description: Builds the one-page morning store report from the dealership catalog. Use when someone asks for the morning report, the daily report or how the stores are doing today.
---

# Morning store report

One page, read in two minutes, for the person signed in.

1. Call `list_metrics`. Use only metrics on that list. Never work out a number another way.
2. Get these with `query_metric`:
   - `retail_sales`, month_to_date, by store, compared with goal
   - `repair_orders`, month_to_date, by store, compared with goal
   - `total_gross`, last_month, by store, compared with last_year
   - `customer_pay_sales`, last_month, by store, compared with last_year
   - `appointments_shown`, yesterday, by store
3. Write `reports/morning-report.html`: a single plain page that prints on one sheet, with no outside files or scripts.
   - **Off pace** comes first. List each store under 80 percent of its goal to date, with the number, the goal to date and the percent. If there are none, say so.
   - Then one table per metric. Show the total, the period it covers and the status from the catalog (agreed, working or proposed) beside the metric name.
   - Use only numbers and percentages the tools returned. Do not explain why a store is off pace. The data does not say.
4. If a metric is refused, put its name and the reason where the table would be. Do not leave it out.
5. In the chat, give the off-pace stores in one or two sentences and say where the page is.
