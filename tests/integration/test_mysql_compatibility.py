"""MySQL 8.4 dialect and transaction compatibility evidence."""

# mypy: disable-error-code="untyped-decorator,no-untyped-call"

from __future__ import annotations

import json
import os
from collections.abc import Iterator
from uuid import uuid4

import allure
import pymysql
import pytest
from qa_core.config.settings import Settings
from qa_core.db import MysqlCompatibilityClient

pytestmark = [pytest.mark.integration, pytest.mark.mysql]


@pytest.fixture(scope="module")
def mysql_client(settings: Settings) -> Iterator[MysqlCompatibilityClient]:
    """Connect to the optional MySQL profile or skip when it is not running."""

    try:
        client = MysqlCompatibilityClient.from_settings(settings)
    except pymysql.MySQLError as exc:
        if os.getenv("QA_REQUIRE_MYSQL") == "1":
            pytest.fail(f"required MySQL compatibility service is unavailable: {exc}")
        pytest.skip(f"MySQL compatibility service is not running: {exc}")
    with client:
        yield client


@pytest.fixture(autouse=True)
def clean_orders(mysql_client: MysqlCompatibilityClient) -> Iterator[None]:
    """Reset the compatibility table around every test."""

    mysql_client.execute("TRUNCATE TABLE compatibility_orders")
    yield
    mysql_client.execute("TRUNCATE TABLE compatibility_orders")


def _external_id(prefix: str) -> str:
    return f"{prefix}-{uuid4().hex[:12]}"


def _insert_order(
    client: MysqlCompatibilityClient,
    external_id: str,
    *,
    status: str = "new",
    total_cents: int = 1000,
    payload: dict[str, object] | None = None,
) -> None:
    client.execute(
        """
        INSERT INTO compatibility_orders
            (external_id, status, total_cents, payload)
        VALUES (%s, %s, %s, %s)
        """,
        (
            external_id,
            status,
            total_cents,
            json.dumps(payload or {"coupon": "WELCOME"}),
        ),
    )


@allure.epic("Quality Engineering Lab")
@allure.feature("Database compatibility")
@allure.story("MySQL runtime")
def test_mysql_runtime_uses_supported_version_charset_and_engine(
    mysql_client: MysqlCompatibilityClient,
) -> None:
    runtime = mysql_client.fetch_one(
        """
        SELECT
            VERSION() AS version,
            @@character_set_database AS charset,
            @@collation_database AS collation_name
        """
    )
    table = mysql_client.fetch_one(
        "SHOW TABLE STATUS LIKE 'compatibility_orders'"
    )

    assert runtime is not None
    assert str(runtime["version"]).startswith("8.4.")
    assert runtime["charset"] == "utf8mb4"
    assert runtime["collation_name"] == "utf8mb4_0900_ai_ci"
    assert table is not None
    assert table["Engine"] == "InnoDB"


@allure.epic("Quality Engineering Lab")
@allure.feature("Database compatibility")
@allure.story("Transactions")
def test_mysql_rollback_discards_uncommitted_rows(
    mysql_client: MysqlCompatibilityClient,
    settings: Settings,
) -> None:
    writer = MysqlCompatibilityClient.from_settings(
        settings,
        autocommit=False,
    )
    reader = MysqlCompatibilityClient.from_settings(
        settings,
        autocommit=True,
    )
    try:
        _insert_order(writer, _external_id("rollback"))
        writer.rollback()

        row = reader.fetch_one("SELECT COUNT(*) AS total FROM compatibility_orders")
        assert row == {"total": 0}
    finally:
        reader.close()
        writer.close()


@allure.epic("Quality Engineering Lab")
@allure.feature("Database compatibility")
@allure.story("Constraints")
def test_mysql_unique_constraint_rejects_duplicate_external_id(
    mysql_client: MysqlCompatibilityClient,
) -> None:
    external_id = _external_id("unique")
    _insert_order(mysql_client, external_id)

    with pytest.raises(pymysql.err.IntegrityError) as error:
        _insert_order(mysql_client, external_id, total_cents=2000)

    row = mysql_client.fetch_one("SELECT COUNT(*) AS total FROM compatibility_orders")
    assert error.value.args[0] == 1062
    assert row == {"total": 1}


@allure.epic("Quality Engineering Lab")
@allure.feature("Database compatibility")
@allure.story("Upsert")
def test_mysql_on_duplicate_key_update_is_idempotent(
    mysql_client: MysqlCompatibilityClient,
) -> None:
    external_id = _external_id("upsert")
    _insert_order(mysql_client, external_id, status="new", total_cents=1000)

    mysql_client.execute(
        """
        INSERT INTO compatibility_orders
            (external_id, status, total_cents, payload)
        VALUES (%s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
            status = VALUES(status),
            total_cents = VALUES(total_cents),
            payload = VALUES(payload)
        """,
        (
            external_id,
            "paid",
            1250,
            json.dumps({"coupon": "RETRY", "source": "mysql-upsert"}),
        ),
    )
    mysql_client.execute(
        """
        INSERT INTO compatibility_orders
            (external_id, status, total_cents, payload)
        VALUES (%s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
            status = VALUES(status),
            total_cents = VALUES(total_cents),
            payload = VALUES(payload)
        """,
        (
            external_id,
            "paid",
            1250,
            json.dumps({"coupon": "RETRY", "source": "mysql-upsert"}),
        ),
    )

    row = mysql_client.fetch_one(
        """
        SELECT
            COUNT(*) AS total,
            MIN(status) AS status,
            MIN(total_cents) AS total_cents
        FROM compatibility_orders
        WHERE external_id = %s
        """,
        (external_id,),
    )
    assert row == {"total": 1, "status": "paid", "total_cents": 1250}


@allure.epic("Quality Engineering Lab")
@allure.feature("Database compatibility")
@allure.story("JSON and planner")
def test_mysql_json_functions_and_status_created_index_are_available(
    mysql_client: MysqlCompatibilityClient,
) -> None:
    paid_rows = [
        (
            _external_id("index-paid"),
            "paid",
            1000 + index,
            json.dumps({"coupon": "WELCOME", "source": "mysql-index"}),
        )
        for index in range(200)
    ]
    mysql_client.executemany(
        """
        INSERT INTO compatibility_orders
            (external_id, status, total_cents, payload)
        VALUES (%s, %s, %s, %s)
        """,
        paid_rows,
    )
    mysql_client.execute("ANALYZE TABLE compatibility_orders")

    json_row = mysql_client.fetch_one(
        """
        SELECT JSON_UNQUOTE(JSON_EXTRACT(payload, '$.coupon')) AS coupon
        FROM compatibility_orders
        WHERE status = 'paid'
        ORDER BY id
        LIMIT 1
        """
    )
    plan = mysql_client.fetch_one(
        """
        EXPLAIN
        SELECT id
        FROM compatibility_orders
        WHERE status = 'paid' AND created_at >= '2000-01-01'
        ORDER BY created_at
        """
    )
    indexes = mysql_client.fetch_all(
        "SHOW INDEX FROM compatibility_orders WHERE Key_name = %s",
        ("idx_compatibility_orders_status_created",),
    )

    assert json_row == {"coupon": "WELCOME"}
    assert plan is not None
    assert "idx_compatibility_orders_status_created" in str(plan["possible_keys"])
    assert [row["Column_name"] for row in indexes] == ["status", "created_at"]


@allure.epic("Quality Engineering Lab")
@allure.feature("Database compatibility")
@allure.story("Isolation")
def test_mysql_default_isolation_is_repeatable_read(
    mysql_client: MysqlCompatibilityClient,
) -> None:
    row = mysql_client.fetch_one("SELECT @@transaction_isolation AS isolation_level")

    assert row == {"isolation_level": "REPEATABLE-READ"}
