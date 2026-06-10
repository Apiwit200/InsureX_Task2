from __future__ import annotations

import json
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field, field_validator


PROJECT_ROOT = Path(__file__).resolve().parents[1]

DEFAULT_DB_PATH = (
    PROJECT_ROOT
    / "data"
    / "database"
    / "insurance_leads.sqlite3"
)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def normalize_phone_number(value: str) -> str:
    digits = re.sub(r"\D", "", value or "")

    # Convert Thai international format, e.g. +66 89... → 089...
    if digits.startswith("66") and len(digits) in {11, 12}:
        digits = "0" + digits[2:]

    if not re.fullmatch(r"\d{9,10}", digits):
        raise ValueError(
            "Phone number must contain 9–10 digits "
            "after normalization."
        )

    return digits


class LeadPayload(BaseModel):
    name: str = Field(
        min_length=2,
        max_length=120,
    )

    occupation: str = Field(
        min_length=2,
        max_length=160,
    )

    income: float = Field(
        ge=0,
    )

    phone: str

    interested_product: str = Field(
        default="unspecified",
        min_length=1,
        max_length=240,
    )

    @field_validator(
        "name",
        "occupation",
        "interested_product",
        mode="before",
    )
    @classmethod
    def clean_text(cls, value: Any) -> str:
        if value is None:
            return "unspecified"

        cleaned = re.sub(
            r"\s+",
            " ",
            str(value),
        ).strip()

        return cleaned or "unspecified"

    @field_validator(
        "phone",
        mode="before",
    )
    @classmethod
    def clean_phone(cls, value: Any) -> str:
        return normalize_phone_number(
            str(value),
        )


SCHEMA_SQL = """
PRAGMA journal_mode = WAL;

CREATE TABLE IF NOT EXISTS leads (
    lead_id INTEGER PRIMARY KEY AUTOINCREMENT,
    thread_id TEXT NOT NULL,
    name TEXT NOT NULL,
    occupation TEXT NOT NULL,
    income REAL NOT NULL CHECK (income >= 0),
    phone TEXT NOT NULL,
    interested_product TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,

    UNIQUE (
        thread_id,
        phone,
        interested_product
    )
);

CREATE TABLE IF NOT EXISTS lead_events (
    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
    lead_id INTEGER NOT NULL,
    event_type TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL,

    FOREIGN KEY (lead_id)
        REFERENCES leads (lead_id)
);
"""


def connect_database(
    db_path: Path | str = DEFAULT_DB_PATH,
) -> sqlite3.Connection:
    db_path = Path(db_path)

    db_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    connection = sqlite3.connect(
        str(db_path),
    )

    connection.row_factory = sqlite3.Row

    return connection


def initialize_database(
    db_path: Path | str = DEFAULT_DB_PATH,
) -> None:
    with connect_database(db_path) as connection:
        connection.executescript(SCHEMA_SQL)


def save_lead_record(
    payload: LeadPayload,
    thread_id: str,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> dict[str, Any]:
    initialize_database(db_path)

    now = utc_now_iso()

    with connect_database(db_path) as connection:
        connection.execute(
            """
            INSERT INTO leads (
                thread_id,
                name,
                occupation,
                income,
                phone,
                interested_product,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)

            ON CONFLICT (
                thread_id,
                phone,
                interested_product
            )
            DO UPDATE SET
                name = excluded.name,
                occupation = excluded.occupation,
                income = excluded.income,
                updated_at = excluded.updated_at
            """,
            (
                thread_id,
                payload.name,
                payload.occupation,
                payload.income,
                payload.phone,
                payload.interested_product,
                now,
                now,
            ),
        )

        row = connection.execute(
            """
            SELECT
                lead_id,
                thread_id,
                name,
                occupation,
                income,
                phone,
                interested_product,
                created_at,
                updated_at
            FROM leads
            WHERE
                thread_id = ?
                AND phone = ?
                AND interested_product = ?
            """,
            (
                thread_id,
                payload.phone,
                payload.interested_product,
            ),
        ).fetchone()

        if row is None:
            raise RuntimeError(
                "Lead record was not found after save."
            )

        saved_record = dict(row)

        connection.execute(
            """
            INSERT INTO lead_events (
                lead_id,
                event_type,
                payload_json,
                created_at
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                saved_record["lead_id"],
                "UPSERT_LEAD",
                json.dumps(
                    saved_record,
                    ensure_ascii=False,
                ),
                now,
            ),
        )

    return saved_record


def list_lead_records(
    thread_id: str | None = None,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> list[dict[str, Any]]:
    initialize_database(db_path)

    with connect_database(db_path) as connection:
        if thread_id:
            rows = connection.execute(
                """
                SELECT
                    lead_id,
                    thread_id,
                    name,
                    occupation,
                    income,
                    phone,
                    interested_product,
                    created_at,
                    updated_at
                FROM leads
                WHERE thread_id = ?
                ORDER BY lead_id
                """,
                (thread_id,),
            ).fetchall()

        else:
            rows = connection.execute(
                """
                SELECT
                    lead_id,
                    thread_id,
                    name,
                    occupation,
                    income,
                    phone,
                    interested_product,
                    created_at,
                    updated_at
                FROM leads
                ORDER BY lead_id
                """
            ).fetchall()

    return [
        dict(row)
        for row in rows
    ]


def delete_demo_leads(
    thread_ids: list[str],
    db_path: Path | str = DEFAULT_DB_PATH,
) -> None:
    if not thread_ids:
        return

    initialize_database(db_path)

    placeholders = ", ".join(
        "?"
        for _ in thread_ids
    )

    with connect_database(db_path) as connection:
        lead_rows = connection.execute(
            f"""
            SELECT lead_id
            FROM leads
            WHERE thread_id IN ({placeholders})
            """,
            thread_ids,
        ).fetchall()

        lead_ids = [
            row["lead_id"]
            for row in lead_rows
        ]

        if lead_ids:
            lead_placeholders = ", ".join(
                "?"
                for _ in lead_ids
            )

            connection.execute(
                f"""
                DELETE FROM lead_events
                WHERE lead_id IN ({lead_placeholders})
                """,
                lead_ids,
            )

        connection.execute(
            f"""
            DELETE FROM leads
            WHERE thread_id IN ({placeholders})
            """,
            thread_ids,
        )
