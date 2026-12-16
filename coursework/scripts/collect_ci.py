import csv
import json
import re
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results" / "ci"


def duration(start, end):
    if not start or not end:
        raise ValueError("Отсутствует время начала или окончания")

    start = datetime.fromisoformat(start.replace("Z", "+00:00"))
    end = datetime.fromisoformat(end.replace("Z", "+00:00"))

    return (end - start).total_seconds()


def step_duration(job, step_name):
    for step in job["steps"]:
        if step["name"] == step_name:
            if step["conclusion"] != "success":
                raise ValueError(
                    f"Шаг {step_name} не завершился успешно"
                )

            return duration(
                step["started_at"],
                step["completed_at"]
            )

    raise ValueError(f"Шаг {step_name} не найден")


with open(RESULTS / "jobs.json", encoding="utf-8") as file:
    data = json.load(file)


rows = []

for job in data["jobs"]:
    match = re.fullmatch(
        r"Run (\d+) - (no-cache|cached)",
        job["name"]
    )

    if not match:
        continue

    repeat = int(match.group(1))
    mode = match.group(2)

    if job["conclusion"] != "success":
        raise ValueError(f"Неудачное измерение: {job['name']}")

    rows.append({
        "repeat": repeat,
        "mode": mode,
        "ci_seconds": duration(
            job["started_at"],
            job["completed_at"]
        ),
        "pip_seconds": step_duration(
            job, "Install dependencies"
        ),
        "restore_seconds": (
            step_duration(job, "Restore pip cache")
            if mode == "cached" else 0
        ),
        "test_seconds": step_duration(job, "Run tests"),
        "job_id": job["id"]
    })


rows.sort(
    key=lambda row: (
        row["repeat"],
        row["mode"] != "no-cache"
    )
)

expected = {
    (repeat, mode)
    for repeat in range(1, 11)
    for mode in ("no-cache", "cached")
}

actual = {
    (row["repeat"], row["mode"])
    for row in rows
}

if len(rows) != 20 or actual != expected:
    raise ValueError("Неполный набор измерений")


output = RESULTS / "measurements.csv"

with open(output, "w", encoding="utf-8", newline="") as file:
    writer = csv.DictWriter(
        file,
        fieldnames=[
            "repeat",
            "mode",
            "ci_seconds",
            "pip_seconds",
            "restore_seconds",
            "test_seconds",
            "job_id"
        ]
    )

    writer.writeheader()
    writer.writerows(rows)


print(f"Обработано измерений: {len(rows)}")
print(f"Результаты сохранены: {output}")

for row in rows:
    print(
        f"Повтор {row['repeat']:2d} | "
        f"{row['mode']:8s} | "
        f"CI: {row['ci_seconds']:6.1f} с | "
        f"pip: {row['pip_seconds']:6.1f} с | "
        f"Кеш: {row['restore_seconds']:5.1f} с | "
        f"Тесты: {row['test_seconds']:5.1f} с"
    )
