import sqlite3
from contextlib import closing

from superjob_project.db.storage import init_db, save_vacancy
from superjob_project.source import Vacancy


def test_save_vacancy_skips_duplicate():
    vacancy = Vacancy(
        source="superjob",
        id=42,
        title="Data Engineer",
        salary_from=None,
        salary_to=150_000,
        published=1_700_000_000,
    )

    with closing(sqlite3.connect(":memory:")) as conn:
        init_db(conn)

        with conn:
            first = save_vacancy(conn, vacancy)
            second = save_vacancy(conn, vacancy)

        count = conn.execute("SELECT COUNT(*) FROM vacancies").fetchone()[0]

    assert (first, second, count) == (1, 0, 1)


def test_save_vacancy_fills_missing_metadata():
    old = Vacancy(
        source="superjob",
        id=42,
        title="Data Engineer",
        salary_from=100_000,
        salary_to=None,
        published=1_700_000_000,
        experience_id=2,
    )
    incoming = Vacancy(
        source="superjob",
        id=42,
        title="Senior Data Engineer",
        salary_from=120_000,
        salary_to=180_000,
        published=1_700_100_000,
        currency="rub",
        experience_id=3,
        firm_name="Пример компании",
    )

    with closing(sqlite3.connect(":memory:")) as conn:
        conn.row_factory = sqlite3.Row
        init_db(conn)

        with conn:
            assert save_vacancy(conn, old) == 1
        before = conn.execute("SELECT * FROM vacancies").fetchone()
        assert before is not None

        with conn:
            assert save_vacancy(conn, incoming) == 0
        after = conn.execute("SELECT * FROM vacancies").fetchone()
        assert after is not None

        assert after["currency"] == "rub"
        assert after["firm_name"] == "Пример компании"
        assert after["experience_id"] == 2

        preserved_columns = (
            "profession",
            "payment_from",
            "payment_to",
            "date_published",
            "first_seen_at",
        )
        for column in preserved_columns:
            assert after[column] == before[column]

        with conn:
            assert save_vacancy(conn, incoming) == 0
        assert conn.execute("SELECT * FROM vacancies").fetchall() == [after]
