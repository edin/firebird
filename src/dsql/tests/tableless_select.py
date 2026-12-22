"""Run with python src/dsql/tests/tableless_select.py path/to/isql."""

import os
from pathlib import Path
import subprocess
import sys
import tempfile


def main(isql):
    isql = Path(isql).resolve()
    env = dict(os.environ, FIREBIRD=str(isql.parent))
    with tempfile.TemporaryDirectory() as directory:
        def run(sql, *, create=False, error=None):
            args = [isql, "-b", "-q", "-user", "SYSDBA"]
            if not create:
                args.append("test.fdb")
            result = subprocess.run(args, cwd=directory, env=env, text=True,
                                    input="set heading off;\n" + sql + "\n",
                                    capture_output=True, timeout=30)
            if error:
                if result.returncode == 0 or error not in result.stderr:
                    raise AssertionError((sql, result.stdout, result.stderr))
            elif result.returncode:
                raise AssertionError((sql, result.stderr))
            return " ".join(result.stdout.split())

        run("""
            create database 'test.fdb';
            create table t (id integer);
            create view v as select 13 as n;
            create table a(n) as select 2 sql /* gap */ security invoker;
            create table b(n) as select 3 disable publication;
            create table c(n) as select 4 enable publication;
            commit;
            insert into t select 42;
            commit;
        """, create=True)

        cases = [
            ("select 1", "1"),
            ("select 2 + 2 as n, upper('firebird') as s", "4 FIREBIRD"),
            ("select 1 where false", ""),
            ("select 1 where true", "1"),
            ("select count(*)", "1"),
            ("select count(*) where false", "0"),
            ("select 1 union all select 2 order by 1", "1 2"),
            ("select (select 42)", "42"),
            ("select (select t.id + 1) from t", "43"),
            ("select * from (select 7 as n) d", "7"),
            ("select * from v", "13"),
            ("select n from t left join v on false", "<null>"),
            ("select n from t left join (select 13 as n) d on false", "<null>"),
            ("select count(*) from rdb$dependencies where rdb$dependent_name = 'V' "
             "and rdb$depended_on_name = 'RDB$DATABASE'", "0"),
            ("with recursive c(n) as (select 1 union all select n + 1 from c "
             "where n < 3) select n from c order by n", "1 2 3"),
            ("select 1 from rdb$database", "1"),
            ("select 1 in (1, 2)", "<true>"),
            ("select 1 optimize for first rows", "1"),
            ("select 1 optimize /* gap */ for all rows", "1"),
            ("select a.n, b.n, c.n from a, b, c", "2 3 4"),
            ("select 1 returning /* gap */ from t", "1"),
            ("select 1 tablespace, 2 returning", "1 2"),
            ("select 1 as returning, 2 as optimize", "1 2"),
            ("set term ^;\nexecute block returns (n integer) as begin "
             "for select (select 42 as x) as cursor cur do begin "
             "n = cur.x; suspend; end end^\nset term ;^\nselect 1", "42 1"),
            ("insert into t select 17 returning id", "17"),
            ("set plan on;\nselect 1", "PLAN (SINGLE ROW) 1"),
        ]
        for alias in ("returning", "disable", "enable", "sql", "optimize", "tablespace"):
            cases.append((f"select d.{alias} from (select 1 {alias}) d", "1"))
            cases.append((f"select 1 {alias} from rdb$database", "1"))

        for sql, expected in cases:
            actual = run(sql + ";")
            if actual != expected:
                raise AssertionError((sql, expected, actual))

        errors = [("select *", "-104"), ("select missing_column", "-206"),
                  ("select 1 with lock", "-104"), ("select 1 from", "-104"),
                  ("create table bad(n) as select 1 in tablespace no_such_space",
                   "Tablespace NO_SUCH_SPACE not found"),
                  ("create table bad(n) as select 1 tablespace no_such_space",
                   "Tablespace NO_SUCH_SPACE not found")]
        for sql, error in errors:
            run(sql + ";", error=error)
        print(f"Passed {len(cases) + len(errors)} tableless SELECT checks")


if __name__ == "__main__":
    main(sys.argv[1])
