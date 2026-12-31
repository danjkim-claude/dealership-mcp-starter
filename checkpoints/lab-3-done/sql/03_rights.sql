-- Lab 3. User rights. Safe to run again.
-- {app}, {leader} and {reader} are filled in with your seat's logins by `uv run lab.py apply`.

-- 1. People, roles and stores -------------------------------------------------------------------

create schema if not exists gov;

create table if not exists gov.people (
  person        text primary key,
  full_name     text not null,
  role          text not null,
  sees_payroll  boolean not null default false,
  can_use_sql   boolean not null default false,
  sql_login     text unique,                  -- their own database login, if they may write SQL
  daily_limit   int not null default 200,
  active        boolean not null default true
);

create table if not exists gov.person_stores (
  person    text not null references gov.people on delete cascade,
  store_id  int not null,
  primary key (person, store_id)
);

-- Filled in once, when the tables are empty. Running this file again never gives access back to someone
-- you removed. Change rights with an update or delete on these two tables.
insert into gov.people (person, full_name, role, sees_payroll, can_use_sql, sql_login)
select * from (values
  ('casey.morgan', 'Casey Morgan', 'Store manager',     false, false, null),
  ('jordan.lee',   'Jordan Lee',   'Store manager',     false, false, null),
  ('riley.brooks', 'Riley Brooks', 'Regional director', false, true,  '{leader}'),
  ('alex.rivera',  'Alex Rivera',  'Group executive',   true,  false, null)
) as v where not exists (select 1 from gov.people);

insert into gov.person_stores (person, store_id)
select * from (values
  ('casey.morgan', 1),
  ('jordan.lee', 3),
  ('riley.brooks', 1), ('riley.brooks', 2), ('riley.brooks', 3),
  ('alex.rivera', 1), ('alex.rivera', 2), ('alex.rivera', 3),
  ('alex.rivera', 4), ('alex.rivera', 5), ('alex.rivera', 6)
) as v where not exists (select 1 from gov.person_stores);

-- 2. The one place that decides who is asking and what they may see --------------------------------

-- On the shared login, the server stamps the person on the session and we trust the stamp.
-- On any other login, the login itself is the person and a stamp is ignored. Someone who can write
-- SQL can write any stamp they like, which is why they get their own login.
create or replace function gov.current_person() returns text
language sql stable security definer set search_path = gov, pg_temp as $$
  select person from gov.people
  where active and case when session_user = '{app}' then person = current_setting('app.person', true)
                        else sql_login = session_user end
$$;

create or replace function gov.my_scope()
returns table (person text, role text, sees_payroll boolean, can_use_sql boolean, daily_limit int)
language sql stable security definer set search_path = gov, pg_temp as $$
  select p.person, p.role, p.sees_payroll, p.can_use_sql, p.daily_limit
  from gov.people p where p.person = gov.current_person()
$$;

create or replace function gov.my_stores() returns setof int
language sql stable security definer set search_path = gov, pg_temp as $$
  select store_id from gov.person_stores where person = gov.current_person()
$$;

create or replace function gov.can_see_payroll() returns boolean
language sql stable security definer set search_path = gov, pg_temp as $$
  select coalesce((select sees_payroll from gov.my_scope()), false)
$$;

-- 3. Secure views. Every row is filtered by the person. No stamp means no rows. ----------------------

drop schema if exists secure cascade;
create schema secure;

create view secure.sandbox_info with (security_barrier) as
  select today, data_from, data_through from raw.sandbox_info;

create view secure.stores with (security_barrier) as
  select store_id, store_name from raw.stores where store_id in (select gov.my_stores());

create view secure.deals with (security_barrier) as
  select deal_no, store_id, contract_date, deal_type, sale_class, deal_status, stock_type,
         sale_price, front_gross, back_gross
  from raw.deals where store_id in (select gov.my_stores());

create view secure.repair_orders with (security_barrier) as
  select ro_no, store_id, closed_date, pay_type, labor_sale, parts_sale, voided
  from raw.repair_orders where store_id in (select gov.my_stores());

create view secure.leads with (security_barrier) as
  select lead_id, store_id, created_date, lead_source
  from raw.leads where store_id in (select gov.my_stores());

create view secure.appointments with (security_barrier) as
  select appointment_id, lead_id, store_id, created_date, appointment_date, status
  from raw.appointments where store_id in (select gov.my_stores());

create view secure.expenses with (security_barrier) as
  select store_id, month, account, department, amount
  from raw.expenses where store_id in (select gov.my_stores());

create view secure.goals with (security_barrier) as
  select store_id, month, goal_name, goal
  from raw.goals where store_id in (select gov.my_stores());

-- Employee codes are left out on purpose. No metric needs them.
create view secure.payroll with (security_barrier) as
  select store_id, pay_month, department, gross_pay
  from raw.payroll where store_id in (select gov.my_stores()) and (select gov.can_see_payroll());

-- 4. Who may open what. Views are named one by one, never "all tables in schema". --------------------

revoke all on all functions in schema gov from public;
grant usage on schema gov, secure to {app}, {leader};
grant execute on function gov.current_person(), gov.my_scope(), gov.my_stores(), gov.can_see_payroll()
  to {app}, {leader};

grant select on secure.sandbox_info, secure.stores, secure.deals, secure.repair_orders, secure.leads,
  secure.appointments, secure.expenses, secure.goals to {app}, {leader};
grant select on secure.payroll to {app};      -- not to the SQL login

-- 5. Close the Lab 1 door. ----------------------------------------------------------------------------

revoke all on all tables in schema raw from {reader};
revoke all on schema raw from {reader};
