-- Lab 4. Audit log, limits and the backlog. Safe to run again. It never clears the log.

create table if not exists gov.audit_log (
  id        bigint generated always as identity primary key,
  asked_at  timestamptz not null default now(),
  person    text not null,
  tool      text not null,
  question  text,
  detail    jsonb not null default '{}',
  outcome   text not null check (outcome in ('answered', 'refused', 'no_definition', 'error')),
  reason    text,
  row_count int
);

create table if not exists gov.backlog (
  id        bigint generated always as identity primary key,
  asked_at  timestamptz not null default now(),
  person    text not null,
  question  text not null,
  missing   text not null,
  done      boolean not null default false
);

-- The server can add to the log through these functions. It cannot read, change or delete it.
-- The person comes from the session, so a caller cannot log a question under another name.

create or replace function gov.log_question(
  p_tool text, p_question text, p_detail jsonb, p_outcome text, p_reason text, p_rows int)
returns void language sql security definer set search_path = gov, pg_temp as $$
  insert into gov.audit_log (person, tool, question, detail, outcome, reason, row_count)
  values (coalesce(gov.current_person(), '(not recognised)'), p_tool, p_question, p_detail, p_outcome, p_reason, p_rows)
$$;

create or replace function gov.add_to_backlog(p_question text, p_missing text)
returns void language sql security definer set search_path = gov, pg_temp as $$
  insert into gov.backlog (person, question, missing)
  values (coalesce(gov.current_person(), '(not recognised)'), p_question, p_missing)
$$;

create or replace function gov.questions_today() returns int
language sql stable security definer set search_path = gov, pg_temp as $$
  select count(*)::int from gov.audit_log
  where person = gov.current_person() and asked_at >= date_trunc('day', now())
$$;

revoke all on function gov.log_question(text, text, jsonb, text, text, int), gov.add_to_backlog(text, text),
  gov.questions_today() from public;
grant execute on function gov.log_question(text, text, jsonb, text, text, int), gov.add_to_backlog(text, text),
  gov.questions_today() to {app};
