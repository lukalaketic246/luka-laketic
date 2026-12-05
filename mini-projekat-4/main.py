from __future__ import annotations

import cProfile
import io
import os
import pstats
import random
import statistics
import time
from pathlib import Path

import dask.dataframe as dd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from dask.distributed import Client


DATA_DIR = Path("data")
RESULTS_DIR = Path("results")
DATA_DIR.mkdir(exist_ok=True)
RESULTS_DIR.mkdir(exist_ok=True)


# 1. OPTIMIZACIJA: Monte Carlo simulacija za procjenu broja PI


def monte_carlo_slow(x: np.ndarray, y: np.ndarray) -> float:
    """Spora verzija: Python petlja prolazi kroz sve tačke."""
    inside = 0
    for x_value, y_value in zip(x, y):
        if x_value * x_value + y_value * y_value <= 1.0:
            inside += 1
    return 4.0 * inside / len(x)


def monte_carlo_numpy(x: np.ndarray, y: np.ndarray) -> float:
    """Optimizovana verzija: NumPy obrađuje niz bez Python petlje."""
    inside = np.count_nonzero(x * x + y * y <= 1.0)
    return 4.0 * inside / len(x)


def profile_slow_function(x: np.ndarray, y: np.ndarray) -> str:
    profiler = cProfile.Profile()
    profiler.enable()
    monte_carlo_slow(x, y)
    profiler.disable()

    output = io.StringIO()
    pstats.Stats(profiler, stream=output).sort_stats("cumulative").print_stats(10)
    return output.getvalue()


def measure_optimization() -> dict:
    # Isti ulazni podaci koriste se u obje verzije, pa rezultat mora biti isti.
    number_of_points = 5_000_000
    rng = np.random.default_rng(42)
    x = rng.random(number_of_points)
    y = rng.random(number_of_points)

    profile_text = profile_slow_function(x, y)
    (RESULTS_DIR / "cprofile_slow.txt").write_text(profile_text, encoding="utf-8")

    start = time.perf_counter()
    slow_result = monte_carlo_slow(x, y)
    slow_seconds = time.perf_counter() - start

    # Ponavljamo brzu verziju i uzimamo medijanu mjerenja.
    numpy_times = []
    numpy_result = None
    for _ in range(5):
        start = time.perf_counter()
        numpy_result = monte_carlo_numpy(x, y)
        numpy_times.append(time.perf_counter() - start)
    numpy_seconds = statistics.median(numpy_times)

    # Isti nizovi daju identičan broj tačaka unutar kruga.
    if slow_result != numpy_result:
        raise AssertionError("Python i NumPy verzija nijesu dale isti rezultat.")

    speedup = slow_seconds / numpy_seconds
    return {
        "points": number_of_points,
        "python_seconds": slow_seconds,
        "numpy_seconds": numpy_seconds,
        "speedup": speedup,
        "pi_result": float(numpy_result),
    }


# 2. DASK: Parquet skup podataka i skaliranje sa 1, 2 i 4 radnika


def create_parquet_data() -> list[str]:
    """Pravi 20 Parquet fajlova, svaki sa podesivim brojem redova."""
    number_of_files = int(os.getenv("N_FILES", "20"))
    rows_per_file = int(os.getenv("ROWS_PER_FILE", "100000"))
    rng = np.random.default_rng(123)

    countries = np.array(["Crna Gora", "Srbija", "Hrvatska", "BiH", "Albanija"])
    paths = []

    for file_number in range(number_of_files):
        path = DATA_DIR / f"sales_{file_number:02d}.parquet"
        if not path.exists():
            frame = pd.DataFrame({
                "country": rng.choice(countries, size=rows_per_file),
                "amount": rng.uniform(5.0, 5000.0, size=rows_per_file).round(2),
                "timestamp": pd.date_range(
                    "2025-01-01", periods=rows_per_file, freq="s"
                ),
            })
            frame.to_parquet(path, index=False, engine="pyarrow")
        paths.append(str(path))

    return paths


def pandas_groupby(paths: list[str]) -> pd.Series:
    frames = [pd.read_parquet(path, columns=["country", "amount"]) for path in paths]
    frame = pd.concat(frames, ignore_index=True)
    return frame.groupby("country")["amount"].mean().sort_index()


def dask_groupby(paths: list[str], workers: int) -> tuple[pd.Series, float, str]:
    client = Client(
        n_workers=workers,
        threads_per_worker=1,
        processes=False,
        dashboard_address=":0",
        set_as_default=True,
    )
    dashboard = client.dashboard_link

    try:
        frame = dd.read_parquet(paths, columns=["country", "amount"])
        result = frame.groupby("country")["amount"].mean().compute()
        result = result.compute() if hasattr(result, "compute") else result
        return result.sort_index(), 0.0, dashboard
    finally:
        client.close()


def measure_dask(paths: list[str]) -> tuple[list[dict], pd.Series]:
    start = time.perf_counter()
    pandas_result = pandas_groupby(paths)
    pandas_seconds = time.perf_counter() - start

    measurements = [{
        "method": "Pandas",
        "workers": 1,
        "seconds": pandas_seconds,
        "speedup_vs_pandas": 1.0,
    }]

    dask_one_worker_seconds = None
    for workers in (1, 2, 4):
        start = time.perf_counter()
        dask_result, _, dashboard = dask_groupby(paths, workers)
        elapsed = time.perf_counter() - start

        # Provjera da Dask daje iste rezultate kao Pandas.
        # Dask i Pandas mogu koristiti razlicite tipove indeksa (string dtype),
        # zato prvo poredimo nazive grupa kao obicne stringove, a zatim vrijednosti.
        pandas_labels = [str(label) for label in pandas_result.index]
        dask_labels = [str(label) for label in dask_result.index]
        if pandas_labels != dask_labels:
            raise AssertionError("Pandas i Dask nijesu vratili iste grupe.")
        if not np.allclose(
            pandas_result.to_numpy(dtype=float),
            dask_result.to_numpy(dtype=float),
            rtol=1e-10,
            atol=1e-10,
            equal_nan=True,
        ):
            raise AssertionError("Pandas i Dask nijesu dali iste prosjecne vrijednosti.")

        if workers == 1:
            dask_one_worker_seconds = elapsed

        measurements.append({
            "method": f"Dask ({workers} radnika)",
            "workers": workers,
            "seconds": elapsed,
            "speedup_vs_pandas": pandas_seconds / elapsed,
        })

        if workers == 1:
            print(f"Dask dashboard: {dashboard}")


    for item in measurements:
        if item["method"].startswith("Dask"):
            item["speedup_vs_dask_1"] = dask_one_worker_seconds / item["seconds"]
        else:
            item["speedup_vs_dask_1"] = None

    return measurements, pandas_result


def write_report(optimization: dict, dask_rows: list[dict], total_rows: int) -> None:
    opt_table = (
        "| Verzija | Vrijeme (s) | Rezultat PI |\n"
        "|---|---:|---:|\n"
        f"| Python petlja | {optimization['python_seconds']:.4f} | {optimization['pi_result']:.8f} |\n"
        f"| NumPy | {optimization['numpy_seconds']:.4f} | {optimization['pi_result']:.8f} |"
    )

    dask_table = (
        "| Pristup | Radnici | Vrijeme (s) | Ubrzanje prema Pandas-u | Ubrzanje prema Dask 1 |\n"
        "|---|---:|---:|---:|---:|\n"
    )
    for row in dask_rows:
        dask_speedup = (
            f"{row['speedup_vs_dask_1']:.2f}x"
            if row["speedup_vs_dask_1"] is not None else "—"
        )
        dask_table += (
            f"| {row['method']} | {row['workers']} | {row['seconds']:.4f} | "
            f"{row['speedup_vs_pandas']:.2f}x | {dask_speedup} |\n"
        )

    results_df = pd.DataFrame(dask_rows)
    results_df.to_csv(RESULTS_DIR / "dask_results.csv", index=False)

    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    axes[0].bar(
        ["Python petlja", "NumPy"],
        [optimization["python_seconds"], optimization["numpy_seconds"]],
    )
    axes[0].set_title("Monte Carlo: 5 miliona tačaka")
    axes[0].set_ylabel("Vrijeme (sekunde)")

    axes[1].bar(
        [row["method"] for row in dask_rows],
        [row["seconds"] for row in dask_rows],
    )
    axes[1].set_title(f"Dask skaliranje: {total_rows:,} redova")
    axes[1].set_ylabel("Vrijeme (sekunde)")
    axes[1].tick_params(axis="x", rotation=20)

    fig.tight_layout()
    fig.savefig(RESULTS_DIR / "benchmark.png", dpi=160)
    plt.close(fig)

    readme_path = Path("README.md")
    readme = readme_path.read_text(encoding="utf-8")
    section = (
        "<!-- RESULTS:START -->\n"
        "## Izmjereni rezultati\n\n"
        f"**NumPy ubrzanje:** {optimization['speedup']:.2f}x. "
        f"Procijenjena vrijednost PI: {optimization['pi_result']:.8f}.\n\n"
        f"### Optimizacija\n\n{opt_table}\n\n"
        f"### Dask skaliranje ({total_rows:,} redova)\n\n{dask_table}\n"
        "![Grafik rezultata](results/benchmark.png)\n"
        "<!-- RESULTS:END -->"
    )
    if "<!-- RESULTS:START -->" in readme and "<!-- RESULTS:END -->" in readme:
        before = readme.split("<!-- RESULTS:START -->")[0]
        after = readme.split("<!-- RESULTS:END -->", 1)[1]
        readme = before + section + after
    else:
        readme += "\n\n" + section + "\n"
    readme_path.write_text(readme, encoding="utf-8")

    summary = (
        f"NumPy ubrzanje: {optimization['speedup']:.2f}x\n"
        f"PI rezultat: {optimization['pi_result']:.8f}\n"
        f"Dask skup: {total_rows:,} redova\n"
    )
    (RESULTS_DIR / "summary.txt").write_text(summary, encoding="utf-8")


def main() -> None:
    print("1/2 Profilisanje i NumPy optimizacija...")
    optimization = measure_optimization()

    print("2/2 Kreiranje Parquet podataka i Dask skaliranje...")
    paths = create_parquet_data()
    total_rows = sum(
        pd.read_parquet(path, columns=["amount"]).shape[0] for path in paths
    )
    dask_rows, _ = measure_dask(paths)

    write_report(optimization, dask_rows, total_rows)

    print("\n--- REZULTATI ---")
    print(f"Python: {optimization['python_seconds']:.4f} s")
    print(f"NumPy: {optimization['numpy_seconds']:.4f} s")
    print(f"Ubrzanje: {optimization['speedup']:.2f}x")
    print(f"PI: {optimization['pi_result']:.8f}")
    print(f"Dask skup: {total_rows:,} redova")
    print("Detaljna tabela i grafikon upisani su u README.md i results/.")


if __name__ == "__main__":
    main()
