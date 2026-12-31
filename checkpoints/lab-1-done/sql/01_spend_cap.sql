-- Lab 1. The spend cap, set before anyone asks a question.
-- Any query that runs longer than 10 seconds is stopped. On Snowflake, use a resource monitor as well.
alter database {database} set statement_timeout = '10s';
