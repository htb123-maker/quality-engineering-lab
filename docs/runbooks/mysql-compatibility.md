# MySQL Compatibility Runbook

## Start

```powershell
docker compose -f apps\compose\compose.yaml --profile mysql up `
  --detach --wait --wait-timeout 180 mysql
```

The host port defaults to `13306`; the database is `qa_compat`.

## Run

```powershell
$env:QA_REQUIRE_MYSQL = "1"
uv run pytest tests/integration/test_mysql_compatibility.py -q `
  --junitxml=artifacts/mysql-junit.xml
```

`QA_REQUIRE_MYSQL=1` turns an unavailable service into a failure. Without it,
local runs skip the optional MySQL profile rather than treating a skip as pass.

## Inspect

```powershell
docker compose -f apps\compose\compose.yaml --profile mysql `
  exec mysql mysql -uqa -pqa-compat-password qa_compat `
  -e "SHOW CREATE TABLE compatibility_orders\G"
```

## Stop

```powershell
docker compose -f apps\compose\compose.yaml --profile mysql `
  down --volumes --remove-orphans
```

## Triage

| Symptom | Check | Meaning |
| --- | --- | --- |
| Connection refused | `docker compose ps mysql` | Service or port is unavailable |
| Access denied | `QA_MYSQL_*` values | Client and container credentials differ |
| Table missing | MySQL logs / init scripts | Initialization did not complete |
| Duplicate key not raised | Schema/index inspection | Unique index is missing |
| Planner does not list the index | `SHOW INDEX` and `EXPLAIN` | Index metadata or query shape changed |
| Isolation mismatch | `SELECT @@transaction_isolation` | Server configuration differs from expectation |

A missing Docker daemon is `BLOCKED`, not a passing MySQL run.
