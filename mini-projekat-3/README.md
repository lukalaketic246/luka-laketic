# Mini projekat 3: Testiran i obezbijedjen API

## Opis
Jednostavan REST API za upravljanje zadacima, napravljen pomocu FastAPI. Sadrzi dva endpointa.

## Pokretanje
Potrebni su Python 3.11+ i uv.

```bash
uv sync --all-groups
uv run uvicorn main:app --reload
```

API dokumentacija: http://127.0.0.1:8000/docs

## Endpointi

| Metod | Putanja | Opis |
|---|---|---|
| GET | `/tasks` | Vraca sve zadatke |
| POST | `/tasks` | Kreira novi zadatak |

Primjer POST tijela:

```json
{"title": "Uciti FastAPI", "description": "Zavrsiti mini projekat"}
```

## Testiranje
```bash
uv run pytest -v
```
Testovi obuhvataju uspjesno citanje i kreiranje, podrazumijevani opis, prazan naziv,
naziv koji sadrzi samo razmake, nedostajuci naziv, predug naziv, predug opis i duplikat.
Ukupno je 10 testova.

## GitHub Actions
Workflow se pokrece na `push` i `pull_request`, a izvrsava Ruff, Mypy i Pytest.

## Bezbjednosne provjere
```bash
uv run bandit -r main.py
uv run pip-audit
```
Bandit trazi nesigurne obrasce u kodu, a pip-audit provjerava poznate ranjivosti zavisnosti.
Nalaze treba provjeriti, popraviti azuriranjem ili obrazloziti ako nijesu primjenljivi.

## Rizici i mjere smanjenja

1. **Nevalidni ili preveliki unosi:** Pydantic ogranicava naziv na 100, a opis na 500 karaktera;
   prazni nazivi se odbijaju.
2. **Duplirani zadaci:** API provjerava nazive bez obzira na velika i mala slova i vraca HTTP 409.
3. **Ranjive biblioteke:** `pip-audit` provjerava zavisnosti; biblioteke treba redovno azurirati.
4. **Nesigurni obrasci u kodu:** `bandit` se koristi za staticku bezbjednosnu analizu.
5. **Greske nakon izmjena:** GitHub Actions automatski pokrece provjere na svaki push i pull request.

## Struktura projekta
```text
mini-projekat-3/
├── .github/workflows/ci.yml
├── tests/
│   ├── conftest.py
│   └── test_api.py
├── .gitignore
├── main.py
├── pyproject.toml
└── README.md
```

## Upotreba AI alata
AI alat je koriscen za predlog strukture projekta, nacrt API endpointa, testova,
GitHub Actions workflow-a i dokumentacije rizika. Kod i testove treba pregledati
i lokalno izvrsiti prije predaje.
