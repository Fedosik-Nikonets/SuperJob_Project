import pytest

from superjob_project.clean_text import clean_text, strip_salary


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("З/п от 55 000 до 65 000 руб.", "<SALARY>"),
        ("оклад 120 000 на руки", "<SALARY> на руки"),
        ("от 100 до 150 тыс. руб.", "<SALARY>"),
        ("платим 150k gross", "<SALARY> gross"),
        ("Python 3.12, опыт от 3 лет, оклад 150 000 ₽", "Python 3.12, опыт от 3 лет, <SALARY>"),
    ],
)
def test_strip_salary_masks_amounts(text, expected):
    assert strip_salary(text) == expected


@pytest.mark.parametrize(
    "text",
    [
        "График 5/2",
        "10 тренингов в год",
        "3 рубрики",
        "Опыт от 3 до 5 лет",
        "10 тыс. пользователей",
        "Зарплата выплачивается 2 раза в месяц",
        "Телефон +7 900 123-45-67",
    ],
)
def test_strip_salary_keeps_other_numbers(text):
    assert strip_salary(text) == text


def test_strip_salary_masks_bare_amount_in_title():
    assert strip_salary("Аналитик (от 200 000)", is_title=True) == "Аналитик (<SALARY>)"


def test_strip_salary_allows_missing_text():
    assert strip_salary(None) == ""


@pytest.mark.parametrize(
    "text",
    [
        "5 лет опыта",
        "Опыт от 3 до 5 лет",
        "В 2025 году запустили продукт",
        "Выплата зарплаты 2 раза в месяц",
        "Офис в 5 минутах от метро",
    ],
)
def test_strip_salary_keeps_experience_years_and_counts(text):
    assert strip_salary(text) == text


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Компенсация спорта на 57 000 р. в год", "Компенсация спорта на <SALARY> в год"),
        ("Вилка: $72 589 – $96 785", "Вилка: <SALARY>"),
        ("Зарплата на старте 120-200 тыс. руб./мес.", "Зарплата на старте <SALARY>/мес."),
    ],
)
def test_strip_salary_masks_other_writings(text, expected):
    assert strip_salary(text) == expected


def test_clean_text_removes_html_before_salary():
    html = "<p>Условия:<br />Оклад:&nbsp;120&nbsp;000 руб.</p>"
    assert clean_text(html) == "Условия: <SALARY>"


def test_clean_text_handles_empty():
    assert clean_text(None) == ""
    assert clean_text("") == ""
