# Asiakassovellus

Desktop-sovellus (Python + PySide6), joka hakee datan API:sta Nginxin kautta. Sovellus ei ota yhteyttä tietokantaan suoraan.

## Asennus

```powershell
cd client
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Asetukset

Kopioi `.env.example` tiedostoksi `.env` ja kirjoita siihen proxy-kontin osoite (kurssin ohjeissa).

```
API_BASE_URL=http://<proxy-osoite>
```

Ilman `.env`-tiedostoa sovellus käyttää osoitetta `http://localhost:5000` (paikallinen Flask).

## Käynnistys

```powershell
python main.py
```

Sovellus hakee käynnistyessä kaikki asiakkaat. Hakukenttä rajaa tuloksia nimen tai tunnuksen perusteella.
