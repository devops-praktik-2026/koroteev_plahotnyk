import csv
import shutil
import subprocess
import tempfile
import time

from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "services" / "orders"
DOCKERFILES = ROOT / "coursework" / "docker"
RESULTS = ROOT / "coursework" / "results" / "docker"

RESULTS.mkdir(parents=True, exist_ok=True)

VARIANTS = [
    ("A", "unoptimized", "coursework-a"),
    ("B", "optimized", "coursework-b"),
]

SCENARIOS = [
    ("S1", "Первичная сборка"),
    ("S2", "Без изменений"),
    ("S3", "Изменение кода"),
    ("S4", "Изменение зависимостей"),
]

rows = []


def save_results():
    with (RESULTS / "measurements.csv").open(
        "w", newline="", encoding="utf-8"
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "variant",
                "dockerfile",
                "scenario",
                "description",
                "duration_seconds",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)


def build(context, variant, name, builder, scenario, description):
    log_path = RESULTS / f"{variant}_{scenario}.log"

    command = [
        "docker", "buildx", "build",
        "--builder", builder,
        "--platform", "linux/amd64",
        "--progress=plain",
        "--load",
        "-f", str(DOCKERFILES / f"Dockerfile.{name}"),
        "-t", f"coursework-orders:{name}",
        str(context),
    ]

    print(
        f"\n[{variant} / {scenario}] {description}",
        flush=True,
    )

    with log_path.open("w", encoding="utf-8") as log:
        start = time.perf_counter()

        result = subprocess.run(
            command,
            stdout=log,
            stderr=subprocess.STDOUT,
        )

        duration = time.perf_counter() - start

    if result.returncode != 0:
        raise RuntimeError(
            f"Ошибка сборки. Смотри журнал: {log_path}"
        )

    rows.append({
        "variant": variant,
        "dockerfile": name,
        "scenario": scenario,
        "description": description,
        "duration_seconds": round(duration, 3),
    })

    save_results()

    print(f"Время: {duration:.3f} с", flush=True)


def main():
    with tempfile.TemporaryDirectory(
        prefix="coursework-docker-"
    ) as temp:
        context = Path(temp)

        shutil.copytree(
            SOURCE / "orders",
            context / "orders",
            ignore=shutil.ignore_patterns(
                "__pycache__", "*.pyc", ".env", ".env.*"
            ),
        )

        shutil.copy2(
            SOURCE / "pyproject.toml",
            context / "pyproject.toml",
        )

        shutil.copy2(
            DOCKERFILES / "constraints.txt",
            context / "constraints.txt",
        )

        main_file = context / "orders" / "main.py"
        project_file = context / "pyproject.toml"

        original_code = main_file.read_bytes()
        original_project = project_file.read_bytes()

        constraints = (
            context / "constraints.txt"
        ).read_text().lower()

        if "humanize==" in constraints:
            raise RuntimeError(
                "Пакет humanize уже присутствует "
                "в зависимостях."
            )

        for scenario, description in SCENARIOS:
            # Восстанавливаем исходное состояние.
            main_file.write_bytes(original_code)
            project_file.write_bytes(original_project)

            if scenario == "S3":
                main_file.write_bytes(
                    original_code
                    + b"\n# Coursework cache experiment\n"
                )

            elif scenario == "S4":
                text = original_project.decode("utf-8")

                marker = "dependencies = ["

                if marker not in text:
                    raise RuntimeError(
                        "Не найден список зависимостей."
                    )

                text = text.replace(
                    marker,
                    marker + '\n    "humanize==4.11.0",',
                    1,
                )

                project_file.write_text(
                    text, encoding="utf-8"
                )

            for variant, name, builder in VARIANTS:
                build(
                    context,
                    variant,
                    name,
                    builder,
                    scenario,
                    description,
                )

    print("\nВсе измерения завершены.")
    print(f"Результаты: {RESULTS / 'measurements.csv'}")


if __name__ == "__main__":
    main()
