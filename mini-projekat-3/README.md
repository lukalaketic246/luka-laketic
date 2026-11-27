# Mini projekat 3: Testiran i obezbijeđen API

## Opis projekta

Projekat predstavlja jednostavan REST API za upravljanje zadacima, napravljen pomoću FastAPI biblioteke. API omogućava prikaz postojećih zadataka i dodavanje novih.

## Pokretanje projekta

Instalacija potrebnih biblioteka:

```bash
uv sync --all-groups
```

Pokretanje aplikacije:

```bash
uv run uvicorn main:app --reload
```

Dokumentacija API-ja dostupna je na adresi:

`http://127.0.0.1:8000/docs`

## API endpointi

- **GET /tasks** – prikazuje sve zadatke.
- **POST /tasks** – dodaje novi zadatak.

## Testiranje

Za pokretanje testova koristi se komanda:

```bash
uv run pytest -v
```

Projekat sadrži 10 testova koji provjeravaju ispravnost rada API-ja.

## GitHub Actions

GitHub Actions se koristi za automatsku provjeru projekta prilikom svakog push-a i pull request-a.

U okviru CI procesa pokreću se:

- **Ruff** – provjera kvaliteta i stila Python koda.
- **Mypy** – provjera tipova podataka.
- **Pytest** – automatsko pokretanje testova.

## Sigurnosne provjere

Za provjeru bezbjednosti koriste se sljedeći alati:

```bash
uv run bandit -r main.py
uv run pip-audit
```

- **Bandit** – provjerava Python kod i traži potencijalne sigurnosne probleme.
- **pip-audit** – provjerava korišćene biblioteke i poznate ranjivosti.

## Analiza rizika i mjere smanjenja

1. **Rizik: Nevalidni ulazni podaci**
   - *Opis:* Korisnik može poslati neispravne ili neočekivane podatke prilikom dodavanja zadatka.
   - *Mjera:* Koristi se validacija podataka kako bi se neispravni zahtjevi odbili.

2. **Rizik: Duplirani zadaci**
   - *Opis:* Korisnik može pokušati da doda zadatak koji već postoji.
   - *Mjera:* Provjerava se da li zadatak već postoji prije dodavanja novog.

3. **Rizik: Zastarjele biblioteke**
   - *Opis:* Korišćene biblioteke mogu sadržati poznate sigurnosne ranjivosti.
   - *Mjera:* Koristi se `pip-audit` za provjeru zavisnosti i pronalaženje poznatih ranjivosti.

4. **Rizik: Sigurnosni problemi u kodu**
   - *Opis:* U kodu se mogu nalaziti potencijalni sigurnosni propusti.
   - *Mjera:* Koristi se alat `Bandit` za analizu Python koda.

5. **Rizik: Greške nakon izmjena**
   - *Opis:* Nove izmjene mogu izazvati greške u postojećim funkcionalnostima.
   - *Mjera:* GitHub Actions automatski pokreće provjere i testove nakon svake izmjene na repozitorijumu.

## Upotreba AI alata

AI alati korišćeni su kao pomoć pri pisanju i provjeri koda, testova i dokumentacije. Dobijena rješenja su pregledana i testirana.
