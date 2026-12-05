from __future__ import annotations

import cProfile
import io
import pstats
import time
from pathlib import Path

import dask.dataframe as dd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from dask.distributed import Client, LocalCluster

RESULTS = Path("results")
DATA_DIR = Path("data")
RESULTS.mkdir(exist_ok=True)
DATA_DIR.mkdir(exist_ok=True)

# Parametri se mogu smanjiti na slabijem računaru.
MONTE_CARLO_POINTS = 5_000_000
ROWS_FOR_DASK = 2_000_000
PARQUET_FILES = 4


def monte_carlo_slow(x: np.ndarray, y: np.ndarray) -> int:
    """Broji tačke unutar jediničnog kruga pomoću Python petlje."""
    inside = 0
    for i in range(len(x)):
        if x[i] * x[i] + y[i] * y[i] <= 1.0:
            inside += 1
    return inside


def monte_carlo_numpy(x: np.ndarray, y: np.ndarray) -> int:
    """Isti proračun vektorizovan pomoću NumPy."""
    return int(np.count_nonzero(x * x + y * y <= 1.0))


def profile_function(func, x, y, filename: str) -> None:
    profiler = cProfile.Profile()
    profiler.enable()
    func(x, y)
    profiler.disable()

    output = io.StringIO()
    pstats.Stats(profiler, stream=output).sort_stats("cumulative").print_stats(15)
    (RESULTS / filename).write_text(output.getvalue(), encoding="utf-8")


def measure(func, *args, repeats: int = 3) -> tuple[int, float]:
    """Mjeri prosječno vrijeme, uz odvojeno izvršavanje funkcije."""
    durations = []
    result = None
    for _ in range(repeats):
        start = time.perf_counter()
        result = func(*args)
        durations.append(time.perf_counter() - start)
    return int(result), float(np.mean(durations))


def create_parquet_data() -> list[str]:
    """Pravi više Parquet datoteka koje predstavljaju veći skup podataka."""
    expected_files = [str(DATA_DIR / f"sales_{i}.parquet") for i in range(PARQUET_FILES)]
    if all(Path(path).exists() for path in expected_files):
        return expected_files

    rng = np.random.default_rng(2026)
    rows_per_file = ROWS_FOR_DASK // PARQUET_FILES
    countries = np.array(["Montenegro", "Serbia", "Croatia", "Bosnia", "Albania"])

    for i, path in enumerate(expected_files):
        df = pd.DataFrame({
            "country": rng.choice(countries, size=rows_per_file),
            "amount": rng.uniform(5.0, 500.0, size=rows_per_file).round(2),
            "day": rng.integers(1, 366, size=rows_per_file),
        })
        df.to_parquet(path, index=False)
        print(f"Kreirana datoteka: {path}")

    return expected_files


def pandas_aggregation(paths: list[str]) -> pd.DataFrame:
    frames = [pd.read_parquet(path) for path in paths]
    data = pd.concat(frames, ignore_index=True)
    return (
        data.groupby("country", as_index=False)["amount"]
        .mean()
        .sort_values("country")
        .reset_index(drop=True)
    )


def dask_aggregation(paths: list[str], workers: int) -> tuple[pd.DataFrame, str, float]:
    """Pokreće Dask lokalni klaster sa zadatim brojem radnika."""
    cluster = LocalCluster(
        n_workers=workers,
        threads_per_worker=1,
        processes=False,
        dashboard_address=":0",
    )
    client = Client(cluster)
    try:
        dashboard = client.dashboard_link
        print(f"Dask dashboard ({workers} radnika): {dashboard}")
        ddf = dd.read_parquet(paths)
        result = (
            ddf.groupby("country")["amount"]
            .mean()
            .compute()
            .reset_index()
            .sort_values("country")
            .reset_index(drop=True)
        )
        return result, dashboard, workers
    finally:
        client.close()
        cluster.close()


def main() -> None:
    print("1) PROFILISANJE I NUMPY OPTIMIZACIJA")
    rng = np.random.default_rng(42)
    x = rng.random(MONTE_CARLO_POINTS)
    y = rng.random(MONTE_CARLO_POINTS)

    slow_result, slow_time = measure(monte_carlo_slow, x, y, repeats=1)
    numpy_result, numpy_time = measure(monte_carlo_numpy, x, y, repeats=5)

    # Verifikacija: isti ulazni podaci i potpuno isti broj tačaka.
    if slow_result != numpy_result:
        raise AssertionError("Rezultati Python i NumPy verzije nijesu isti.")

    speedup = slow_time / numpy_time
    profile_function(monte_carlo_slow, x, y, "cprofile_python.txt")
    profile_function(monte_carlo_numpy, x, y, "cprofile_numpy.txt")

    pi_estimate = 4.0 * numpy_result / MONTE_CARLO_POINTS

    print(f"Python petlja: {slow_time:.4f} s")
    print(f"NumPy:         {numpy_time:.4f} s")
    print(f"Ubrzanje:      {speedup:.2f}x")
    print(f"Procjena pi:   {pi_estimate:.6f}")
    print(f"Isti rezultat: {slow_result == numpy_result}")

    if speedup < 5:
        print(
            "UPOZORENJE: ubrzanje je manje od 5x na ovom računaru. "
            "Povećaj MONTE_CARLO_POINTS i ponovi mjerenje."
        )

    print("\n2) DASK SKALIRANJE")
    paths = create_parquet_data()

    start = time.perf_counter()
    pandas_result = pandas_aggregation(paths)
    pandas_time = time.perf_counter() - start
    print(f"Pandas: {pandas_time:.4f} s")

    scaling_rows = []
    dashboards = []
    for workers in (1, 2, 4):
        start = time.perf_counter()
        dask_result, dashboard, _ = dask_aggregation(paths, workers)
        elapsed = time.perf_counter() - start

        # Provjera da Dask daje iste prosjeke kao Pandas.
        pd.testing.assert_frame_equal(
            pandas_result,
            dask_result,
            check_dtype=False,
            check_exact=False,
            rtol=1e-10,
            atol=1e-10,
        )
        scaling_rows.append({
            "metoda": f"Dask ({workers} radnika)",
            "radnici": workers,
            "vrijeme_s": elapsed,
            "ubrzanje_u_odnosu_na_pandas": pandas_time / elapsed,
        })
        dashboards.append(f"{workers} radnika: {dashboard}")
        print(
            f"Dask ({workers} radnika): {elapsed:.4f} s | "
            f"odnos Pandas/Dask: {pandas_time / elapsed:.2f}x"
        )

    results = pd.DataFrame([
        {
            "metoda": "Python petlja",
            "radnici": 1,
            "vrijeme_s": slow_time,
            "ubrzanje_u_odnosu_na_pandas": 1.0,
        },
        {
            "metoda": "NumPy",
            "radnici": 1,
            "vrijeme_s": numpy_time,
            "ubrzanje_u_odnosu_na_pandas": speedup,
        },
        {
            "metoda": "Pandas (Dask skup)",
            "radnici": 1,
            "vrijeme_s": pandas_time,
            "ubrzanje_u_odnosu_na_pandas": 1.0,
        },
        *scaling_rows,
    ])
    results.to_csv(RESULTS / "benchmark_results.csv", index=False)

    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    axes[0].bar(["Python petlja", "NumPy"], [slow_time, numpy_time])
    axes[0].set_title("Monte Carlo: optimizacija")
    axes[0].set_ylabel("Vrijeme (sekunde)")

    dask_labels = ["Pandas"] + [f"Dask {n}" for n in (1, 2, 4)]
    dask_times = [pandas_time] + [row["vrijeme_s"] for row in scaling_rows]
    axes[1].bar(dask_labels, dask_times)
    axes[1].set_title("Dask skaliranje")
    axes[1].set_ylabel("Vrijeme (sekunde)")
    fig.tight_layout()
    fig.savefig(RESULTS / "benchmark.png", dpi=160)
    plt.close(fig)

    table = (
        "| Metoda | Radnici | Vrijeme (s) | Odnos ubrzanja |\\n"
        "|---|---:|---:|---:|\\n"
        + "\\n".join(
            f"| {row.metoda} | {row.radnici} | {row.vrijeme_s:.4f} | "
            f"{row.ubrzanje_u_odnosu_na_pandas:.2f}x |"
            for row in results.itertuples(index=False)
        )
    )

    summary = f"""# Automatski izmjereni rezultati

- Broj Monte Carlo tačaka: {MONTE_CARLO_POINTS:,}
- Broj redova za Dask: {ROWS_FOR_DASK:,}
- Broj Parquet datoteka: {PARQUET_FILES}
- Python rezultat: {slow_result}
- NumPy rezultat: {numpy_result}
- Procjena broja pi: {pi_estimate:.6f}
- Ubrzanje NumPy: {speedup:.2f}x
- Rezultati Python i NumPy verzije su identični: **DA**

## Tabela mjerenja

{table}

## Dask dashboard

Dashboard linkovi su prikazani u terminalu tokom izvršavanja. Dashboard je dostupan dok je odgovarajući lokalni Dask klaster aktivan.
"""
    (RESULTS / "summary.md").write_text(summary, encoding="utf-8")
    (RESULTS / "dask_dashboard_links.txt").write_text(
        "\n".join(dashboards), encoding="utf-8"
    )

    readme_path = Path("README.md")
    readme = readme_path.read_text(encoding="utf-8")
    marker_start, marker_end = "<!-- RESULTS:START -->", "<!-- RESULTS:END -->"
    section = (
        marker_start + "\n"
        "## Stvarni rezultati mjerenja\n\n"
        f"- Broj Monte Carlo tačaka: {MONTE_CARLO_POINTS:,}\n"
        f"- Broj Dask redova: {ROWS_FOR_DASK:,}\n"
        f"- Ubrzanje NumPy: **{speedup:.2f}x**\n"
        f"- Rezultati Python i NumPy verzije su identični: **DA**\n\n"
        f"{table}\n\n"
        "![Grafik optimizacije i skaliranja](results/benchmark.png)\n"
        + marker_end
    )
    if marker_start in readme and marker_end in readme:
        before = readme.split(marker_start)[0]
        after = readme.split(marker_end)[1]
        readme = before + section + after
    else:
        readme += "\n\n" + section + "\n"
    readme_path.write_text(readme, encoding="utf-8")

    print("\nRezultati su sačuvani u folderu results/.")
    print("README.md je automatski dopunjen izmjerenim rezultatima.")


if __name__ == "__main__":
    main()
