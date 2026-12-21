"""Утечка зарплаты через текст и через работодателя."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import KFold, cross_val_predict

from superjob_project.features import build_dataset, load_vacancies, mae
from superjob_project.models import tfidf_ridge
from superjob_project.report import markdown_table, rub
from superjob_project.split import group_folds, make_groups

DEFAULT_DB = Path(__file__).resolve().parents[1] / "data" / "vacancies.sqlite"
VARIANTS = {"Сырой текст": "text_raw", "Очищенный текст": "text_clean"}


def main() -> None:
    # Блок 1. Аргументы
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--n-splits", type=int, default=5)
    args = parser.parse_args()

    # Блок 2. Данные
    data = build_dataset(load_vacancies(args.db))
    y = data["target"]
    masked = data["salary_masked"].to_numpy()
    print(
        f"Размечено: {len(data)}, работодателей: {make_groups(data).nunique()}, "
        f"регулярка сработала: {masked.sum()}"
    )

    # Блок 3. Разбиения
    splits = {
        "KFold": list(KFold(args.n_splits, shuffle=True, random_state=42).split(data)),
        "GroupKFold": list(group_folds(data, n_splits=args.n_splits)),
    }

    # Блок 4. Предсказания: 2 текста × 2 разбиения
    oof: dict[tuple[str, str], np.ndarray] = {}
    for variant, column in VARIANTS.items():
        for split_name, folds in splits.items():
            oof[variant, split_name] = cross_val_predict(tfidf_ridge(column), data, y, cv=folds)

    # Блок 5. Таблица 1
    table_cv = pd.DataFrame({s: {v: rub(mae(y, oof[v, s])) for v in VARIANTS} for s in splits})
    print("\n### MAE, ₽: KFold против GroupKFold\n")
    print(markdown_table(table_cv, "Текст"))

    # Блок 6. Таблица 2
    rows = {}
    for variant in VARIANTS:
        pred = oof[variant, "GroupKFold"]
        rows[variant] = {
            f"Все ({len(y)})": rub(mae(y, pred)),
            f"Регулярка сработала ({masked.sum()})": rub(mae(y[masked], pred[masked])),
            f"Не сработала ({(~masked).sum()})": rub(mae(y[~masked], pred[~masked])),
        }
    print("\n### MAE, ₽, GroupKFold: где регулярка вырезала сумму и где нет\n")
    print(markdown_table(pd.DataFrame(rows).T, "Текст"))


if __name__ == "__main__":
    main()
