"""Small synchronous MySQL compatibility client for dialect-focused tests."""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from types import TracebackType
from typing import Any, Self

import pymysql
from pymysql.connections import Connection
from pymysql.cursors import DictCursor

from qa_core.config.settings import Settings

Params = Sequence[Any] | Mapping[str, Any]


class MysqlCompatibilityClient:
    """Execute repeatable compatibility checks against an isolated MySQL schema."""

    def __init__(
        self,
        *,
        host: str,
        port: int,
        user: str,
        password: str,
        database: str,
        connect_timeout: int = 5,
        autocommit: bool = True,
    ) -> None:
        self._connection: Connection = pymysql.connect(
            host=host,
            port=port,
            user=user,
            password=password,
            database=database,
            charset="utf8mb4",
            cursorclass=DictCursor,
            connect_timeout=connect_timeout,
            autocommit=autocommit,
        )

    @classmethod
    def from_settings(
        cls,
        settings: Settings,
        *,
        autocommit: bool = True,
    ) -> Self:
        """Open the optional local MySQL compatibility database."""

        return cls(
            host=settings.mysql_host,
            port=settings.mysql_port,
            user=settings.mysql_user,
            password=settings.mysql_password.get_secret_value(),
            database=settings.mysql_database,
            connect_timeout=settings.mysql_connect_timeout_seconds,
            autocommit=autocommit,
        )

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.close()

    def close(self) -> None:
        """Close the underlying MySQL connection."""

        self._connection.close()

    def begin(self) -> None:
        """Start an explicit transaction."""

        self._connection.begin()

    def commit(self) -> None:
        """Commit the active transaction."""

        self._connection.commit()

    def rollback(self) -> None:
        """Roll back the active transaction."""

        self._connection.rollback()

    def execute(self, sql: str, params: Params | None = None) -> int:
        """Run one statement and return the affected row count."""

        with self._connection.cursor() as cursor:
            cursor.execute(sql, params)
            return int(cursor.rowcount)

    def executemany(self, sql: str, params: Sequence[Sequence[Any]]) -> int:
        """Run one statement for each parameter sequence."""

        with self._connection.cursor() as cursor:
            cursor.executemany(sql, params)
            return int(cursor.rowcount)

    def fetch_all(self, sql: str, params: Params | None = None) -> list[dict[str, Any]]:
        """Run one query and return every row as a mapping."""

        with self._connection.cursor() as cursor:
            cursor.execute(sql, params)
            rows = cursor.fetchall()
        return [dict(row) for row in rows]

    def fetch_one(
        self,
        sql: str,
        params: Params | None = None,
    ) -> dict[str, Any] | None:
        """Run one query and return the first row, if any."""

        with self._connection.cursor() as cursor:
            cursor.execute(sql, params)
            row = cursor.fetchone()
        return dict(row) if row is not None else None

    @contextmanager
    def transaction(self) -> Iterator[Self]:
        """Commit on success and roll back on any exception."""

        self.begin()
        try:
            yield self
        except BaseException:
            self.rollback()
            raise
        else:
            self.commit()
