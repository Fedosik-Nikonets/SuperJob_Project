from collections.abc import Iterator

import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold


def make_groups(df: pd.DataFrame) -> pd.Series:
    """Номер группы для GroupKFold: работодатель, а без работодателя — своя группа."""
    client = df["client_id"].astype("Int64")
    known = client.notna() & (client > 0)
    return client.where(known, -df["id"]).astype("int64")


def time_holdout(df: pd.DataFrame, days: int = 14) -> tuple[pd.Index, pd.Index, pd.Timestamp]:
    """Train — всё до границы, test — последние `days` дней по дате публикации."""
    published = pd.to_datetime(df["date_published"], utc=True, format="ISO8601")
    cutoff = published.max().normalize() - pd.Timedelta(days=days - 1)
    test_mask = published >= cutoff
    return df.index[~test_mask], df.index[test_mask], cutoff


def group_folds(
    df: pd.DataFrame, n_splits: int = 5
) -> Iterator[tuple[np.ndarray, np.ndarray]]:
    """Фолды GroupKFold: позиции строк train и valid."""
    groups = make_groups(df)
    yield from GroupKFold(n_splits=n_splits).split(df, groups=groups)