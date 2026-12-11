import re

from bs4 import BeautifulSoup

NUMBER = r"(?:\d{1,3}(?:[ .  ]\d{3})+|\d+)(?:[.,]\d+)?"
BIG_NUMBER = r"(?:\d{1,3}(?:[ .  ]\d{3})+|\d{4,})(?:[.,]\d+)?"
THOUSANDS = r"(?:тыс(?:яч[аиу]?)?\b\.?|[kк]\b)"
RUBLES = r"(?:₽|руб(?:ль|ля|лей)?\b\.?|р\.|rub\b)"
SCALED_NUMBER = rf"{NUMBER}(?:\s*{THOUSANDS})?"
MONEY = rf"(?:{BIG_NUMBER}|{NUMBER}\s*{THOUSANDS})"
RANGE_SEP = r"\s*(?:до|[-–—])\s*"

AMOUNT = rf"(?:(?:от|до)\s+)?{SCALED_NUMBER}(?:{RANGE_SEP}{SCALED_NUMBER})?"
WORD_AMOUNT = rf"(?:(?:от|до)\s+)?(?:{SCALED_NUMBER}{RANGE_SEP}{MONEY}|{MONEY})"
DOLLAR_AMOUNT = rf"\$\s?{SCALED_NUMBER}(?:{RANGE_SEP}\$?\s?{SCALED_NUMBER})?"
SALARY_WORD = r"\b(?:з/п|зп|зарплат\w*|оклад\w*|доход\w*|заработн\w*\s+плат\w*|платим|salary)\b"

SALARY_RE = re.compile(
    rf"{SALARY_WORD}[\s:=–—-]*{WORD_AMOUNT}(?:\s*{RUBLES})?"
    rf"|(?<!\w){AMOUNT}\s*{RUBLES}"
    rf"|{DOLLAR_AMOUNT}",
    flags=re.IGNORECASE,
)

TITLE_NUMBER = r"(?:\d{5,}|\d{2,3}(?:[   ]\d{3})+)"
TITLE_SALARY_RE = re.compile(
    rf"\(\s*(?:от|до)\s+{TITLE_NUMBER}(?:\s*(?:до|[-–—])\s*{TITLE_NUMBER})?\s*\)",
    flags=re.IGNORECASE,
)


def strip_html(text: str | None) -> str:
    """Убрать HTML-теги и сущности, схлопнуть пробелы."""
    if not text:
        return ""
    plain = BeautifulSoup(text, "html.parser").get_text(" ")
    return re.sub(r"\s+", " ", plain).strip()


def strip_salary(text: str | None, *, is_title: bool = False) -> str:
    if text is None:
        return ""
    cleaned = SALARY_RE.sub("<SALARY>", text)
    if is_title:
        cleaned = TITLE_SALARY_RE.sub("(<SALARY>)", cleaned)
    return cleaned


def clean_text(text: str | None, *, is_title: bool = False) -> str:
    """Полная очистка: сначала HTML, потом зарплата."""
    return strip_salary(strip_html(text), is_title=is_title)
