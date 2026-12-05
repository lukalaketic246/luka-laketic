# Mini projekat 4: Optimizacija i skaliranje

## 1. Cilj

Projekat prati postupak sa predavanja iz nedjelje 7 i 8: prvo se mjeri i profilise spora funkcija, zatim se optimizuje NumPy vektorizacijom uz provjeru istog rezultata, a potom se obrada većeg skupa podataka skalira pomoću Dask-a.

## 2. Profilisanje i optimizacija

Odabrana je Monte Carlo simulacija za procjenu broja PI, ista vrsta zadatka kao u vježbi sa predavanja iz nedjelje 7.

- `monte_carlo_slow` prolazi kroz 5 miliona tačaka običnom Python `for` petljom.
- `monte_carlo_numpy` koristi NumPy vektorizaciju (`np.count_nonzero`) bez Python petlje po elementima.
- Obje funkcije koriste potpuno iste nizove `x` i `y`, pa se provjerava identičan rezultat.
- Vrijeme se mjeri pomoću `time.perf_counter`, a usko grlo se prikazuje pomoću `cProfile`.

Ubrzanje se računa formulom:

`ubrzanje = vrijeme Python petlje / vrijeme NumPy verzije`

Profil funkcije nalazi se u `results/cprofile_slow.txt`.

## 3. Dask skaliranje

Drugi dio prati vježbu sa predavanja iz nedjelje 8. Program generiše 20 Parquet fajlova sa kolonama `country`, `amount` i `timestamp`. Podrazumijevano se pravi 100.000 redova po fajlu (ukupno 2 miliona redova), kako bi projekat mogao da se pokrene i na običnom laptopu.

Isti zadatak – prosječan iznos po zemlji – izvršava se:
1. Pandas-om kao osnovnim mjerenjem
2. Dask-om sa 1 radnikom
3. Dask-om sa 2 radnika
4. Dask-om sa 4 radnika

Dask koristi `dd.read_parquet`, grupisanje i `.compute()`. Pokreće se lokalni Dask klaster pomoću `dask.distributed.Client`, a ispisuje se i adresa nadzorne table (dashboard).

Rezultati Pandas-a i Dask-a provjeravaju se međusobnim poređenjem. Ubrzanje se mjeri, ne pretpostavlja. Dask može biti sporiji na manjim skupovima zbog režijskih troškova, što je naglašeno i na predavanju.

## 4. Pokretanje

Koristi Python 3.11–3.14 i `uv`.

```bash
uv sync
uv run python main.py
```

Za veći skup podataka može se podesiti broj redova po Parquet fajlu prije pokretanja:

```powershell
$env:ROWS_PER_FILE="250000"
uv run python main.py
```

To daje 5 miliona redova kroz 20 fajlova. Podrazumijevana vrijednost je 100.000 redova po fajlu.

## 5. Rezultati

Program automatski upisuje izmjerene vrijednosti u ovaj README, kao i u:
- `results/dask_results.csv` – tabela mjerenja za Pandas i Dask
- `results/benchmark.png` – grafikon poređenja
- `results/cprofile_slow.txt` – profil spore funkcije
- `results/summary.txt` – kratak sažetak

<!-- RESULTS:START -->
## Izmjereni rezultati

**NumPy ubrzanje:** 22.06x. Procijenjena vrijednost PI: 3.14185760.

### Optimizacija

| Verzija | Vrijeme (s) | Rezultat PI |
|---|---:|---:|
| Python petlja | 1.2999 | 3.14185760 |
| NumPy | 0.0589 | 3.14185760 |

### Dask skaliranje (2,000,000 redova)

| Pristup | Radnici | Vrijeme (s) | Ubrzanje prema Pandas-u | Ubrzanje prema Dask 1 |
|---|---:|---:|---:|---:|
| Pandas | 1 | 0.2111 | 1.00x | — |
| Dask (1 radnika) | 1 | 1.0936 | 0.19x | 1.00x |
| Dask (2 radnika) | 2 | 0.9327 | 0.23x | 1.17x |
| Dask (4 radnika) | 4 | 0.7415 | 0.28x | 1.47x |

![Grafik rezultata](results/benchmark.png)
<!-- RESULTS:END -->

## 6. Zaključak

NumPy vektorizacija uklanja trošak Python petlje po svakom elementu. Da bi ubrzanje bilo prihvaćeno, rezultat mora ostati isti i vrijeme mora biti izmjereno na istom ulazu.

Dask omogućava podjelu tabelarne obrade na više radnika. Poređenje 1, 2 i 4 radnika pokazuje kako se mijenja vrijeme izvršavanja. Skaliranje nije nužno linearno: dio posla je serijski, a raspodjela podataka i komunikacija imaju dodatni trošak (Amdahlov zakon).

## 7. Upotrijebljeni AI upiti

1. „Predloži primjer spore numeričke funkcije koju mogu optimizovati NumPy vektorizacijom.“
2. „Kako da profilisem Python funkciju pomoću cProfile i izmjerim vrijeme pomoću time.perf_counter?“
3. „Kako da napravim Parquet fajlove i obradim ih pomoću Dask DataFrame-a?“
4. „Kako da uporedim Pandas i Dask sa 1, 2 i 4 radnika i provjerim da su rezultati isti?“
5. „Kako da automatski napravim tabelu i grafikon izmjerenih rezultata u README fajlu?“

AI je korišćen kao pomoć pri organizaciji primjera, koda i izvještaja. Mjerenja i provjera rezultata izvršavaju se lokalno pokretanjem programa.
