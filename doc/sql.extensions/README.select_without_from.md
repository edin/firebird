# SELECT without FROM

The FROM clause can be omitted when a query does not need a table.
The query starts with one row and no input columns. Expressions, filtering
and aggregation work as usual.

```sql
select 1 as n;                       -- one row containing 1
select current_timestamp;
select 1 where false;                -- no rows
select count(*);                     -- 1
select count(*) where false;         -- 0
select 1 as n union all select 2;    -- two rows
```

A bare `SELECT *` requires a source. A subquery can still reference
columns from an enclosing query.

```sql
select (select t.n + 1) as result
from (select 41 as n) t;
```

The engine does not implicitly read `RDB$DATABASE`. The legacy plan for
`SELECT 1` is `PLAN (SINGLE ROW)`.
