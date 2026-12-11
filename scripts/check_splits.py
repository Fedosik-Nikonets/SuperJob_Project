"""Этапы 2.4–2.5: группы для GroupKFold и временной holdout, проверка пересечений."""

import sqlite3
from pathlib import Path

import pandas as pd

from superjob_project.split import group_folds, make_groups, time_holdout

DB_PATH = Path(__file__).resolve().parents[1] / "data" / "vacancies.sqlite"

with sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True) as conn:
    df = pd.read_sql_query(
        """
        SELECT id, client_id, firm_name, date_published,
               payment_from, payment_to, currency
        FROM vacancies
        """,
        conn,
    )

has_salary = df["payment_from"].notna() | df["payment_to"].notna()
labeled = df[has_salary & (df["currency"] == "rub")].reset_index(drop=True)

for name, data in [("все вакансии", df), ("с рублёвой зарплатой", labeled)]:
    groups = make_groups(data)
    print(f"\n=== {name}: {len(data)} строк, {groups.nunique()} групп")
    print(f"без работодателя (своя группа): {(groups < 0).sum()}")
    print("крупнейшие группы:", groups.value_counts().head(3).to_dict())

    for k, (tr, va) in enumerate(group_folds(data), start=1):
        shared = set(groups.iloc[tr]) & set(groups.iloc[va])
        print(f"фолд {k}: train {len(tr)}, valid {len(va)}, общих групп {len(shared)}")
        assert not shared

    train_idx, test_idx, cutoff = time_holdout(data, days=14)
    dates = pd.to_datetime(data["date_published"], utc=True, format="ISO8601")
    print(f"граница: {cutoff:%Y-%m-%d}; train {len(train_idx)}, test {len(test_idx)}")
    print(
        f"train: {dates[train_idx].min():%d.%m}–{dates[train_idx].max():%d.%m}, "
        f"test: {dates[test_idx].min():%d.%m}–{dates[test_idx].max():%d.%m}"
    )
    assert dates[train_idx].max() < dates[test_idx].min()
    assert set(data.loc[train_idx, "id"]).isdisjoint(data.loc[test_idx, "id"])

    shared_emp = set(groups[train_idx]) & set(groups[test_idx])
    in_test = groups[test_idx].isin(shared_emp).sum()
    print(f"работодателей и там и там: {len(shared_emp)}; их строк в test: {in_test}")
