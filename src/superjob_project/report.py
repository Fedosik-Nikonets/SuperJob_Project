"""Печать таблиц в markdown."""

import pandas as pd


def rub(value: float) -> str:
    return f"{value:,.0f}".replace(",", " ")


def markdown_table(table: pd.DataFrame, index_name: str = "") -> str:
    header = [index_name, *map(str, table.columns)]
    lines = [
        "| " + " | ".join(header) + " |",
        "| --- | " + " | ".join("---:" for _ in table.columns) + " |",
    ]
    for index, *values in table.itertuples(name=None):
        lines.append("| " + " | ".join([str(index), *map(str, values)]) + " |")
    return "\n".join(lines)
