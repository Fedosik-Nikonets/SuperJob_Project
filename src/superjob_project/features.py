"""Таргет и тексты вакансии для моделей зарплаты."""

import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

from superjob_project.clean_text import clean_text, strip_html

TEXT_COLUMNS = ["profession", "work", "candidat", "compensation"]
MIN_SALARY = 15_000
MAX_SALARY = 1_500_000


def load_vacancies(db_path: Path) -> pd.DataFrame:
    with sqlite3.connect(f"file:{db_path}?mode=ro", uri=True) as conn:
        return pd.read_sql_query("SELECT * FROM vacancies", conn)


def salary_target(df: pd.DataFrame) -> pd.Series:
    """Середина вилки или единственная граница, в рублях; иначе NaN."""
    low = pd.to_numeric(df["payment_from"], errors="coerce").where(lambda s: s > 0)
    high = pd.to_numeric(df["payment_to"], errors="coerce").where(lambda s: s > 0)
    broken = low.notna() & high.notna() & (low > high)
    target = pd.concat([low, high], axis=1).mean(axis=1).where(~broken)

    currency = df["currency"].astype("string").str.strip().str.lower()
    rub = currency.isna() | currency.eq("rub")
    plausible = target.between(MIN_SALARY, MAX_SALARY)
    return target.where(rub & plausible).astype("float64")


def _text(df: pd.DataFrame, column: str) -> pd.Series:
    return df[column].astype("string").fillna("").astype(str)


def raw_text(df: pd.DataFrame) -> pd.Series:
    """Без HTML, но суммы зарплаты на месте."""
    parts = [_text(df, col).map(strip_html) for col in TEXT_COLUMNS]
    return pd.concat(parts, axis=1).agg(" ".join, axis=1).str.strip()


def cleaned_text(df: pd.DataFrame) -> pd.Series:
    """Тот же текст, суммы заменены на <SALARY>."""
    parts = [
        _text(df, col).map(lambda t, title=(col == "profession"): clean_text(t, is_title=title))
        for col in TEXT_COLUMNS
    ]
    return pd.concat(parts, axis=1).agg(" ".join, axis=1).str.strip()


def build_dataset(df: pd.DataFrame) -> pd.DataFrame:
    """Только размеченные вакансии: таргет, оба текста и флаг «регулярка сработала»."""
    target = salary_target(df)
    data = df.loc[target.notna()].copy()
    data["target"] = target[target.notna()]
    data["text_raw"] = raw_text(data)
    data["text_clean"] = cleaned_text(data)
    data["salary_masked"] = data["text_raw"].ne(data["text_clean"])
    return data.reset_index(drop=True)


def mae(y_true, y_pred) -> float:
    return float(np.mean(np.abs(np.asarray(y_true) - np.asarray(y_pred))))