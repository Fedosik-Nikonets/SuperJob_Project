"""Модели зарплаты."""

import numpy as np
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import Ridge
from sklearn.pipeline import Pipeline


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