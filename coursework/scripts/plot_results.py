import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
PLOTS = ROOT / "plots"

PLOTS.mkdir(parents=True, exist_ok=True)


# Общие параметры оформления

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 11,
    "axes.titlesize": 13,
    "axes.labelsize": 11,
    "figure.figsize": (10, 6),
    "figure.dpi": 150,
    "savefig.dpi": 300,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "axes.axisbelow": True
})


def read_csv(path):
    with open(path, encoding="utf-8") as file:
        return list(csv.DictReader(file))


def save_plot(fig, filename):
    fig.tight_layout()

    path = PLOTS / filename

    fig.savefig(
        path,
        dpi=300,
        bbox_inches="tight",
        facecolor="white"
    )

    plt.close(fig)

    print(f"Создан график: {path.name}")


# Загрузка результатов

docker = read_csv(
    RESULTS / "docker" / "summary.csv"
)

ci = read_csv(
    RESULTS / "ci" / "measurements.csv"
)

stats = read_csv(
    RESULTS / "ci" / "statistics.csv"
)

comparison = read_csv(
    RESULTS / "ci" / "comparison.csv"
)


# ==========================================
# График 1. Продолжительность сборки Docker
# ==========================================

labels = [
    "Первичная\nсборка",
    "Без\nизменений",
    "Изменение\nкода",
    "Изменение\nзависимостей"
]

before = [
    float(row["before_seconds"])
    for row in docker
]

after = [
    float(row["after_seconds"])
    for row in docker
]

x = np.arange(len(labels))
width = 0.35

fig, ax = plt.subplots()

bars_a = ax.bar(
    x - width / 2,
    before,
    width,
    label="Dockerfile A"
)

bars_b = ax.bar(
    x + width / 2,
    after,
    width,
    label="Dockerfile B"
)

ax.set_yscale("log")
ax.set_ylim(1, 2000)

ax.set_ylabel("Продолжительность, с (лог. шкала)")
ax.set_title("Продолжительность сборки Docker-образов")

ax.set_xticks(x)
ax.set_xticklabels(labels)

ax.bar_label(
    bars_a,
    fmt="%.2f",
    padding=3,
    fontsize=9
)

ax.bar_label(
    bars_b,
    fmt="%.2f",
    padding=3,
    fontsize=9
)

ax.legend()

save_plot(fig, "01_docker_duration.png")


# ==========================================
# График 2. Коэффициент ускорения Docker
# ==========================================

speedup = [
    float(row["speedup"])
    for row in docker
]

fig, ax = plt.subplots()

bars = ax.bar(labels, speedup)

ax.axhline(
    1,
    linestyle="--",
    label="Отсутствие ускорения"
)

ax.set_ylabel("Коэффициент ускорения, раз")
ax.set_title("Эффективность оптимизации Dockerfile")

ax.bar_label(
    bars,
    fmt="%.2f",
    padding=4
)

ax.set_ylim(0, max(speedup) * 1.15)

ax.legend()

save_plot(fig, "02_docker_speedup.png")


# ==========================================
# Подготовка данных CI
# ==========================================

no_cache = sorted(
    [row for row in ci if row["mode"] == "no-cache"],
    key=lambda row: int(row["repeat"])
)

cached = sorted(
    [row for row in ci if row["mode"] == "cached"],
    key=lambda row: int(row["repeat"])
)

repeats = [
    int(row["repeat"])
    for row in no_cache
]

ci_no_cache = [
    float(row["ci_seconds"])
    for row in no_cache
]

ci_cached = [
    float(row["ci_seconds"])
    for row in cached
]


# ==========================================
# График 3. Результаты десяти повторов CI
# ==========================================

fig, ax = plt.subplots()

ax.plot(
    repeats,
    ci_no_cache,
    marker="o",
    linewidth=2,
    label="Без кеширования"
)

ax.plot(
    repeats,
    ci_cached,
    marker="s",
    linewidth=2,
    label="С кешированием"
)

ax.set_xticks(repeats)

ax.set_xlabel("Номер измерения")
ax.set_ylabel("Продолжительность, с")

ax.set_title(
    "Продолжительность выполнения задания CI"
)

ax.legend()

save_plot(fig, "03_ci_repeats.png")


# ==========================================
# График 4. Разброс результатов CI
# ==========================================

fig, ax = plt.subplots()

ax.boxplot(
    [ci_no_cache, ci_cached],
    widths=0.45,
    showmeans=True,
    patch_artist=True
)

ax.set_xticks([1, 2])

ax.set_xticklabels([
    "Без кеширования",
    "С кешированием"
])

ax.set_ylabel("Продолжительность, с")

ax.set_title(
    "Распределение продолжительности задания CI"
)

save_plot(fig, "04_ci_boxplot.png")


# ==========================================
# График 5. Среднее и стандартное отклонение
# ==========================================

ci_stats = [
    next(
        row for row in stats
        if row["metric"] == "ci_seconds"
        and row["mode"] == mode
    )
    for mode in ("no-cache", "cached")
]

means = [
    float(row["mean"])
    for row in ci_stats
]

stds = [
    float(row["std"])
    for row in ci_stats
]

fig, ax = plt.subplots()

ax.bar(
    ["Без кеширования", "С кешированием"],
    means,
    yerr=stds,
    capsize=8,
    width=0.5
)

for i, (mean, std) in enumerate(zip(means, stds)):
    ax.text(
        i,
        mean + std + 0.8,
        f"{mean:.2f} ± {std:.2f}",
        ha="center"
    )

ax.set_ylim(
    0,
    max(m + s for m, s in zip(means, stds)) * 1.2
)

ax.set_ylabel("Продолжительность, с")

ax.set_title(
    "Среднее время CI и стандартное отклонение"
)

save_plot(fig, "05_ci_mean_std.png")


# ==========================================
# График 6. Накладные расходы кеширования
# ==========================================

pip_stats = [
    next(
        row for row in stats
        if row["metric"] == "pip_seconds"
        and row["mode"] == mode
    )
    for mode in ("no-cache", "cached")
]

pip_means = [
    float(row["mean"])
    for row in pip_stats
]

restore_mean = float(
    next(
        row["mean"]
        for row in stats
        if row["metric"] == "restore_seconds"
        and row["mode"] == "cached"
    )
)

restore = [0, restore_mean]

fig, ax = plt.subplots()

modes = [
    "Без кеширования",
    "С кешированием"
]

ax.bar(
    modes,
    pip_means,
    width=0.5,
    label="Установка зависимостей"
)

ax.bar(
    modes,
    restore,
    bottom=pip_means,
    width=0.5,
    label="Восстановление кеша"
)

for i in range(2):
    total = pip_means[i] + restore[i]

    ax.text(
        i,
        total + 0.3,
        f"{total:.1f} с",
        ha="center"
    )

    ax.text(
        i,
        pip_means[i] / 2,
        f"{pip_means[i]:.1f} с",
        ha="center"
    )

    if restore[i] > 0:
        ax.text(
            i,
            pip_means[i] + restore[i] / 2,
            f"{restore[i]:.1f} с",
            ha="center"
        )

ax.set_ylim(0, 18)

ax.set_ylabel("Продолжительность, с")

ax.set_title(
    "Затраты времени на подготовку зависимостей"
)

ax.legend()

save_plot(fig, "06_ci_cache_overhead.png")


print("\nВсе графики успешно построены.")
