import pandas as pd

from superjob_project.split import group_folds, make_groups, time_holdout


def make_df() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "id": [1, 2, 3, 4, 5, 6],
            "client_id": [10, 10, None, 0, 20, 30],
            "date_published": [
                "2026-11-01T10:00:00+00:00",
                "2026-11-05T10:00:00+00:00",
                "2026-11-10T10:00:00+00:00",
                "2026-11-20T10:00:00+00:00",
                "2026-11-25T10:00:00+00:00",
                "2026-11-28T23:00:00+00:00",
            ],
        }
    )


def test_anonymous_vacancies_get_own_groups():
    groups = make_groups(make_df())
    assert groups.tolist() == [10, 10, -3, -4, 20, 30]


def test_group_folds_never_share_employer():
    df = make_df()
    groups = make_groups(df)
    for train, valid in group_folds(df, n_splits=3):
        assert set(groups.iloc[train]).isdisjoint(groups.iloc[valid])


def test_time_holdout_puts_last_days_in_test():
    train, test, cutoff = time_holdout(make_df(), days=7)
    assert str(cutoff.date()) == "2026-11-22"
    assert list(test) == [4, 5]
    assert list(train) == [0, 1, 2, 3]
