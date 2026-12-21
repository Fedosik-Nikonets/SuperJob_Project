"""Таргет и тексты вакансии для моделей зарплаты."""

import json
import re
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
    """Размеченные вакансии: таргет, тексты, флаг регулярки и признаки."""
    target = salary_target(df)
    data = df.loc[target.notna()].copy()
    data["target"] = target[target.notna()]
    data["text_raw"] = raw_text(data)
    data["text_clean"] = cleaned_text(data)
    data["salary_masked"] = data["text_raw"].ne(data["text_clean"])
    data["grade"] = data["profession"].map(grade_from_title)
    data = data.join(categorical_features(data)).join(skill_flags(data["text_clean"]))
    return data.reset_index(drop=True)


def mae(y_true, y_pred) -> float:
    return float(np.mean(np.abs(np.asarray(y_true) - np.asarray(y_pred))))


# ---------- Грейд из названия ----------
GRADE_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "lead",
        re.compile(
            r"\b(?:team\s*lead|tech\s*lead|lead|head|cto|тимлид\w*|техлид\w*|"
            r"руководител\w*|начальник\w*|директор\w*|главн\w*|архитектор\w*)\b",
            re.I,
        ),
    ),
    ("senior", re.compile(r"\b(?:senior|сеньор\w*|синьор\w*|старш\w*|ведущ\w*)\b", re.I)),
    ("middle", re.compile(r"\b(?:middle|мидл\w*)\b", re.I)),
    ("junior", re.compile(r"\b(?:junior|джун\w*|младш\w*|начинающ\w*)\b", re.I)),
    ("intern", re.compile(r"\b(?:intern\w*|trainee|стаж[её]р\w*|практикант\w*)\b", re.I)),
]


def grade_from_title(title: str | None) -> str:
    if not title:
        return "unknown"
    for grade, pattern in GRADE_PATTERNS:
        if pattern.search(title):
            return grade
    return "unknown"


# ---------- Словарь навыков (45) ----------
SKILLS: dict[str, str] = {
    "python": r"python|питон",
    "java": r"\bjava\b(?!\s*script)",
    "javascript": r"javascript|\bjs\b",
    "typescript": r"typescript|\bts\b",
    "csharp": r"c#|\.net\b|\bdotnet",
    "cpp": r"c\+\+",
    "go": r"\bgolang\b|\bgo\b",
    "php": r"\bphp\b",
    "kotlin": r"kotlin",
    "swift": r"\bswift\b",
    "onec": r"1\s?[сc]\b",
    "sql": r"\bsql\b",
    "postgres": r"postgres\w*",
    "mysql": r"mysql",
    "oracle": r"oracle",
    "clickhouse": r"clickhouse",
    "mongodb": r"mongo\w*",
    "redis": r"redis",
    "kafka": r"kafka",
    "rabbitmq": r"rabbit\w*",
    "docker": r"docker",
    "kubernetes": r"kubernetes|\bk8s\b",
    "linux": r"linux|unix",
    "git": r"\bgit\b|gitlab|github",
    "ci_cd": r"ci\s*/\s*cd|jenkins|gitlab\s*ci",
    "aws_cloud": r"\baws\b|yandex\s*cloud|облач\w*",
    "react": r"react",
    "vue": r"\bvue",
    "angular": r"angular",
    "django": r"django",
    "fastapi": r"fastapi|flask",
    "spring": r"spring",
    "ml": r"machine\s*learning|машинн\w*\s+обучени\w*|\bml\b",
    "pandas": r"pandas|numpy",
    "excel": r"\bexcel\b",
    "power_bi": r"power\s*bi|tableau|superset",
    "airflow": r"airflow",
    "spark": r"spark|hadoop",
    "rest_api": r"\brest\b|\bapi\b",
    "microservices": r"микросервис\w*|microservice\w*",
    "testing_qa": r"\bqa\b|тестировщик\w*|тестирован\w*|selenium|pytest",
    "devops": r"devops|ansible|terraform",
    "security": r"информационн\w*\s+безопасн\w*|\bсзи\b|pentest",
    "network": r"\bcisco\b|\btcp/ip\b|сетев\w*",
    "english": r"english|английск\w*",
}
SKILL_PATTERNS = {name: re.compile(pat, re.IGNORECASE) for name, pat in SKILLS.items()}


def skill_flags(text: pd.Series) -> pd.DataFrame:
    return pd.DataFrame(
        {
            f"skill_{name}": text.str.contains(pattern, regex=True).astype("int8")
            for name, pattern in SKILL_PATTERNS.items()
        },
        index=text.index,
    )


# ---------- Категориальные признаки ----------
CATEGORICAL_COLUMNS = ["experience", "type_of_work", "place_of_work", "education", "catalogue"]


def _nested_id(raw_json: object, key: str) -> str:
    if not isinstance(raw_json, str) or not raw_json:
        return "missing"
    try:
        value = json.loads(raw_json).get(key)
    except (json.JSONDecodeError, AttributeError):
        return "missing"
    if isinstance(value, dict) and value.get("id") is not None:
        return str(value["id"])
    return "missing"


def _top_catalogue(catalogues: object) -> str:
    if not isinstance(catalogues, str) or not catalogues:
        return "missing"
    try:
        items = json.loads(catalogues)
    except json.JSONDecodeError:
        return "missing"
    for item in items or []:
        for sub in item.get("positions") or []:
            if sub.get("key") is not None:
                return str(sub["key"])
    return "missing"


def categorical_features(df: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "experience": df["experience_id"].astype("Int64").astype("string").fillna("missing"),
            "type_of_work": df["raw_json"].map(lambda r: _nested_id(r, "type_of_work")),
            "place_of_work": df["raw_json"].map(lambda r: _nested_id(r, "place_of_work")),
            "education": df["raw_json"].map(lambda r: _nested_id(r, "education")),
            "catalogue": df["catalogues"].map(_top_catalogue),
        },
        index=df.index,
    )
