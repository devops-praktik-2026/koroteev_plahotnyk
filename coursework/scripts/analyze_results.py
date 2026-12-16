import csv
import statistics
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"


def read_csv(path):
    with open(path, encoding="utf-8") as file:
        return list(csv.DictReader(file))


def write_csv(path, rows):
    with open(path, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def calculate_stats(values):
    mean = statistics.mean(values)
    variance = statistics.variance(values)
    std = statistics.stdev(values)

    return {
        "count": len(values),
        "total": round(sum(values), 3),
        "mean": round(mean, 3),
        "min": min(values),
        "max": max(values),
        "variance": round(variance, 3),
        "std": round(std, 3),
        "cv_percent": round(std / mean * 100, 3)
    }


def compare(before, after):
    return {
        "before_seconds": round(before, 3),
        "after_seconds": round(after, 3),
        "saved_seconds": round(before - after, 3),
        "speedup": round(before / after, 3),
        "reduction_percent": round(
            (1 - after / before) * 100, 3
        )
    }


# ==========================================
# 1. Анализ эксперимента Docker
# ==========================================

docker = read_csv(
    RESULTS / "docker" / "measurements.csv"
)

docker_summary = []

for scenario in ("S1", "S2", "S3", "S4"):
    a = next(
        row for row in docker
        if row["scenario"] == scenario
        and row["variant"] == "A"
    )

    b = next(
        row for row in docker
        if row["scenario"] == scenario
        and row["variant"] == "B"
    )

    docker_summary.append({
        "scenario": scenario,
        "description": a["description"],
        **compare(
            float(a["duration_seconds"]),
            float(b["duration_seconds"])
        )
    })

write_csv(
    RESULTS / "docker" / "summary.csv",
    docker_summary
)


# ==========================================
# 2. Анализ эксперимента CI
# ==========================================

ci = read_csv(
    RESULTS / "ci" / "measurements.csv"
)

groups = {
    mode: [row for row in ci if row["mode"] == mode]
    for mode in ("no-cache", "cached")
}

for mode, rows in groups.items():
    repeats = {int(row["repeat"]) for row in rows}

    if len(rows) != 10 or repeats != set(range(1, 11)):
        raise ValueError(
            f"Неполная выборка для режима {mode}"
        )


def get_values(rows, metric):
    if metric == "dependencies_seconds":
        return [
            float(row["pip_seconds"])
            + float(row["restore_seconds"])
            for row in rows
        ]

    return [float(row[metric]) for row in rows]


metrics = (
    "ci_seconds",
    "pip_seconds",
    "dependencies_seconds",
    "test_seconds"
)

ci_summary = []
ci_comparison = []

for metric in metrics:
    for mode, rows in groups.items():
        values = get_values(rows, metric)

        ci_summary.append({
            "metric": metric,
            "mode": mode,
            **calculate_stats(values)
        })

    before = statistics.mean(
        get_values(groups["no-cache"], metric)
    )

    after = statistics.mean(
        get_values(groups["cached"], metric)
    )

    ci_comparison.append({
        "metric": metric,
        **compare(before, after)
    })


# Отдельная статистика восстановления кеша

ci_summary.append({
    "metric": "restore_seconds",
    "mode": "cached",
    **calculate_stats(
        get_values(groups["cached"], "restore_seconds")
    )
})


write_csv(
    RESULTS / "ci" / "statistics.csv",
    ci_summary
)

write_csv(
    RESULTS / "ci" / "comparison.csv",
    ci_comparison
)


# ==========================================
# 3. Сравнение отдельных повторов CI
# ==========================================

pairs = []

for repeat in range(1, 11):
    a = next(
        row for row in groups["no-cache"]
        if int(row["repeat"]) == repeat
    )

    b = next(
        row for row in groups["cached"]
        if int(row["repeat"]) == repeat
    )

    pairs.append({
        "repeat": repeat,
        **compare(
            float(a["ci_seconds"]),
            float(b["ci_seconds"])
        )
    })

write_csv(
    RESULTS / "ci" / "paired_comparison.csv",
    pairs
)


# ==========================================
# 4. Вывод результатов
# ==========================================

print("\n=== DOCKER ===")

for row in docker_summary:
    print(
        f"{row['scenario']}: "
        f"{row['before_seconds']} -> "
        f"{row['after_seconds']} с; "
        f"ускорение: {row['speedup']}x; "
        f"экономия: {row['reduction_percent']}%"
    )

print("\n=== CI ===")

for row in ci_comparison:
    print(
        f"{row['metric']}: "
        f"{row['before_seconds']} -> "
        f"{row['after_seconds']} с; "
        f"ускорение: {row['speedup']}x; "
        f"экономия: {row['reduction_percent']}%"
    )

print("\n=== СРАВНЕНИЕ ПОВТОРОВ CI ===")

print("Ускорение:", sum(
    row["saved_seconds"] > 0 for row in pairs
))

print("Замедление:", sum(
    row["saved_seconds"] < 0 for row in pairs
))

print("Без изменений:", sum(
    row["saved_seconds"] == 0 for row in pairs
))

print("\nОбработка результатов завершена.")
