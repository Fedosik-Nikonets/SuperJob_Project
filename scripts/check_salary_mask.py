"""Этап 2.3: где срабатывает очистка зарплаты и что именно она вырезает."""

import random
import sqlite3
from pathlib import Path

from superjob_project.clean_text import SALARY_RE, TITLE_SALARY_RE, strip_html

DB_PATH = Path(__file__).resolve().parents[1] / "data" / "vacancies.sqlite"
conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
rows = conn.execute("SELECT id, profession, candidat FROM vacancies").fetchall()

with_text = hit_title = hit_desc = hit_any = 0
matches: list[tuple[int, str]] = []

for vacancy_id, title, candidat in rows:
    description = strip_html(candidat)
    if description:
        with_text += 1
    in_title = bool(TITLE_SALARY_RE.search(title) or SALARY_RE.search(title))
    found = list(SALARY_RE.finditer(description))
    hit_title += in_title
    hit_desc += bool(found)
    hit_any += in_title or bool(found)
    for m in found:
        left = max(0, m.start() - 40)
        context = (
            f"{description[left : m.start()]}[[{m.group()}]]{description[m.end() : m.end() + 20]}"
        )
        matches.append((vacancy_id, context))

print(f"Вакансий всего: {len(rows)}, с текстом: {with_text}")
print(f"Сработало в названии: {hit_title}")
print(f"Сработало в описании: {hit_desc} ({hit_desc / with_text:.1%} от вакансий с текстом)")
print(f"Хотя бы где-то: {hit_any}; всего совпадений: {len(matches)}")

random.seed(42)
for vacancy_id, context in random.sample(matches, min(50, len(matches))):
    print(vacancy_id, "|", context)
