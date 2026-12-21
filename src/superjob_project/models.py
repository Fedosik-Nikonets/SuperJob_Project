"""Модели зарплаты."""

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, RegressorMixin
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import Ridge
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from superjob_project.features import CATEGORICAL_COLUMNS, SKILLS


def _tfidf() -> TfidfVectorizer:
    return TfidfVectorizer(ngram_range=(1, 2), min_df=2, max_df=0.9, sublinear_tf=True)


def _log_ridge(features: ColumnTransformer, alpha: float) -> TransformedTargetRegressor:
    """Ridge учится на log(зарплаты), предсказание возвращается в рубли."""
    model = Pipeline([("features", features), ("ridge", Ridge(alpha=alpha))])
    return TransformedTargetRegressor(regressor=model, func=np.log, inverse_func=np.exp)


def tfidf_ridge(text_column: str, alpha: float = 1.0) -> TransformedTargetRegressor:
    """TF-IDF по одному текстовому столбцу + Ridge."""
    features = ColumnTransformer([("tfidf", _tfidf(), text_column)])
    return _log_ridge(features, alpha)


class ConstantMedian(RegressorMixin, BaseEstimator):
    """Всегда медиана train: среди констант она минимизирует MAE."""

    def fit(self, X, y):
        self.median_ = float(np.median(y))
        return self

    def predict(self, X):
        return np.full(len(X), self.median_)


class GroupMedian(RegressorMixin, BaseEstimator):
    """Медиана train в группе; редкая или новая группа получает общую медиану."""

    def __init__(self, column: str, min_count: int = 3) -> None:
        self.column = column
        self.min_count = min_count

    def fit(self, X, y):
        y = pd.Series(np.asarray(y), index=X.index)
        stats = y.groupby(X[self.column]).agg(["median", "size"])
        self.medians_ = stats.loc[stats["size"] >= self.min_count, "median"].to_dict()
        self.global_median_ = float(y.median())
        return self

    def predict(self, X):
        return X[self.column].map(self.medians_).fillna(self.global_median_).to_numpy(float)


def full_ridge(alpha: float = 1.0) -> TransformedTargetRegressor:
    """TF-IDF + категории + грейд + навыки."""
    features = ColumnTransformer(
        [
            ("tfidf", _tfidf(), "text_clean"),
            (
                "categorical",
                OneHotEncoder(handle_unknown="ignore", min_frequency=3),
                [*CATEGORICAL_COLUMNS, "grade"],
            ),
            ("skills", "passthrough", [f"skill_{name}" for name in SKILLS]),
        ]
    )
    return _log_ridge(features, alpha)
