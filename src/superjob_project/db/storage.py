import sqlite3
from datetime import UTC, datetime
from pathlib import Path

from superjob_project.source import Vacancy


def init_db(conn: sqlite3.Connection) -> None:
    schema_path = Path(__file__).with_name("schema.sql")
    conn.executescript(schema_path.read_text(encoding="utf-8"))


def save_vacancy(conn: sqlite3.Connection, vacancy: Vacancy) -> int:
    date_published = datetime.fromtimestamp(vacancy.published, UTC).isoformat()
    first_seen_at = datetime.now(UTC).isoformat()

    if not conn.in_transaction:
        conn.execute("BEGIN IMMEDIATE")

    existing_row = conn.execute(
        "SELECT 1 FROM vacancies WHERE source = ? AND id = ?",
        (vacancy.source, vacancy.id),
    ).fetchone()

    conn.execute(
        """
        INSERT INTO vacancies (
            source, id, profession, payment_from, payment_to,
            currency, experience_id, catalogues, client_id, firm_name,
            work, candidat, compensation, raw_json,
            date_published, first_seen_at
        )
        VALUES (
            :source, :id, :profession, :payment_from, :payment_to,
            :currency, :experience_id, :catalogues, :client_id, :firm_name,
            :work, :candidat, :compensation, :raw_json,
            :date_published, :first_seen_at
        )
        ON CONFLICT(source, id) DO UPDATE SET
            currency = COALESCE(vacancies.currency, excluded.currency),
            experience_id = COALESCE(vacancies.experience_id, excluded.experience_id),
            catalogues = COALESCE(vacancies.catalogues, excluded.catalogues),
            client_id = COALESCE(vacancies.client_id, excluded.client_id),
            firm_name = COALESCE(vacancies.firm_name, excluded.firm_name),
            work = COALESCE(vacancies.work, excluded.work),
            candidat = COALESCE(vacancies.candidat, excluded.candidat),
            compensation = COALESCE(vacancies.compensation, excluded.compensation),
            raw_json = COALESCE(vacancies.raw_json, excluded.raw_json)
        """,
        {
            "source": vacancy.source,
            "id": vacancy.id,
            "profession": vacancy.title,
            "payment_from": vacancy.salary_from,
            "payment_to": vacancy.salary_to,
            "currency": vacancy.currency,
            "experience_id": vacancy.experience_id,
            "catalogues": vacancy.catalogues,
            "client_id": vacancy.client_id,
            "firm_name": vacancy.firm_name,
            "work": vacancy.work,
            "candidat": vacancy.candidat,
            "compensation": vacancy.compensation,
            "raw_json": vacancy.raw_json,
            "date_published": date_published,
            "first_seen_at": first_seen_at,
        },
    )

    if existing_row is None:
        return 1
    return 0
