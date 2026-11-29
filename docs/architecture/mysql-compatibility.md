# MySQL Compatibility Topic

## Purpose

MySQL compatibility is an isolated database dialect topic. It does not replace
PostgreSQL as the SUT source of truth. The optional `mysql` Compose profile
proves that the test framework can apply portable transaction and constraint
knowledge without pretending the two databases behave identically.

```mermaid
flowchart LR
    T["pytest MySQL compatibility suite"] --> C["MysqlCompatibilityClient"]
    C --> M["MySQL 8.4 InnoDB"]
    M --> X["Transaction / unique / upsert / JSON / planner / isolation"]
    P["PostgreSQL SUT tests"] -. "same portable intent" .-> C
```

## Scope

The compatibility schema uses:

- an auto-increment primary key;
- a unique business key;
- a status plus creation-time index;
- a JSON payload;
- a check constraint;
- InnoDB transactions and MySQL's default `REPEATABLE-READ` isolation.

The suite covers:

1. Runtime version, `utf8mb4`, collation, and storage engine.
2. Rollback of uncommitted rows.
3. Unique violation behavior.
4. `INSERT ... ON DUPLICATE KEY UPDATE` idempotency.
5. `JSON_EXTRACT` / `JSON_UNQUOTE` and planner-visible index metadata.
6. Default isolation-level observation.

## PostgreSQL Versus MySQL

| Concern | PostgreSQL | MySQL 8.4 |
| --- | --- | --- |
| Upsert | `ON CONFLICT` | `ON DUPLICATE KEY UPDATE` |
| JSON extraction | `->>` | `JSON_UNQUOTE(JSON_EXTRACT(...))` |
| Default isolation | Read Committed | Repeatable Read |
| Identifier behavior | Case-folded unless quoted | Depends on filesystem/lower-case settings |
| Planner evidence | `EXPLAIN (FORMAT JSON)` | `EXPLAIN` rows and `SHOW INDEX` |

These differences are why a MySQL topic is a separate compatibility exercise,
not a claim that the PostgreSQL schema can be copied unchanged.

## Isolation Boundary

- The MySQL database uses the optional `mysql` profile.
- The normal SUT remains PostgreSQL + Redis.
- The MySQL data volume is separate and removed by the CI cleanup step.
- No production database or credential is used.

## Extension Boundary

The topic intentionally does not add:

- a second product persistence layer;
- ORM abstraction with lowest-common-denominator SQL;
- MySQL replication, failover, or production tuning;
- MongoDB or Elasticsearch.
