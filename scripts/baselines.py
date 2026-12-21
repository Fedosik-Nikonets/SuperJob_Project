"""Лестница бейзлайнов на временном holdout."""

import argparse
from pathlib import Path

import pandas as pd

from superjob_project.features import SKILLS, build_dataset, load_vacancies, mae
from superjob_project.models import ConstantMedian, GroupMedian, full_ridge, tfidf_ridge
from superjob_project.report import markdown_table, rub
from superjob_project.split import time_holdout

DEFAULT_DB = Path(__file__).resolve().parents[1] / "data" / "vacancies.sqlite"

LADDER = {
    "Константа: медиана train": ConstantMedian(),
    "Медиана по грейду": GroupMedian("grade"),
    "Медиана по опыту": GroupMedian("experience"),
    "Ridge на TF-IDF": tfidf_ridge("text_clean"),
    "Ridge: TF-IDF + категории + грейд + навыки": full_ridge(),
}


def main() -> None:
    # Блок 1. Аргументы
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--days", type=int, default=14)
    args = parser.parse_args()

    # Блок 2. Данные и разбиение по времени
    data = build_dataset(load_vacancies(args.db))
    train_idx, test_idx, cutoff = time_holdout(data, days=args.days)
    train, test = data.loc[train_idx], data.loc[test_idx]
    print(
        f"Размечено: {len(data)}; граница {cutoff:%Y-%m-%d}; train {len(train)}, test {len(test)}"
    )

    # Блок 3. Проверка признаков глазами
    print("Грейды:", data["grade"].value_counts().to_dict())
    top = data[[f"skill_{name}" for name in SKILLS]].sum().nlargest(10)
    print("Частые навыки:", {k.removeprefix("skill_"): int(v) for k, v in top.items()})

    # Блок 4. Обучение и MAE
    leak_columns = ["target", "payment_from", "payment_to"]
    X_train, y_train = train.drop(columns=leak_columns), train["target"]
    X_test, y_test = test.drop(columns=leak_columns), test["target"]

    rows = {}
    for name, model in LADDER.items():
        model.fit(X_train, y_train)
        rows[name] = {"MAE test, ₽": rub(mae(y_test, model.predict(X_test)))}

    # Блок 5. Таблица
    print(f"\n### Лестница бейзлайнов, временной holdout (test с {cutoff:%d.%m.%Y})\n")
    print(markdown_table(pd.DataFrame(rows).T, "Модель"))


if __name__ == "__main__":
    main()
