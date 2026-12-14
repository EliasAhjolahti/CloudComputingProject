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

## Käyttö

- **Sivupalkki:** *Laitteet* (haku laitetunnuksella), *Asiakkaat* (haku nimellä tai tunnuksella) ja *Tukiohjeet* (haku hakusanalla). *Kysy* tulee myöhemmin.
- **Haku:** asiakkaan nimi tai tunnus (`CUST-002`) listaa asiakkaat. Laitetunnus (`LT-1042`) avaa suoraan kannettavan.
- **Asiakas:** tuplaklikkaa hakutulosta. Näkymässä perustiedot, tukisopimukset (Voimassa / Päättynyt / Tuleva), rekisteröidyt laitteet linkkeinä ja tiketit.
- **Kannettava:** klikkaa laitetta asiakkaan näkymässä. Näkymässä tiedot, omistaja (linkki asiakkaaseen) ja tiketit.
- **Tiketti:** tuplaklikkaa tikettiä. Ikkuna näyttää kuvauksen, tilan ja ratkaisun.
- **Sopimuksen PDF:** *Avaa PDF* asiakkaan näkymässä hakee PDF:n API:sta ja avaa sen koneen omassa PDF-ohjelmassa. Väliaikainen tiedosto poistetaan, kun sovellus suljetaan.
- **Tukiohjeet:** hakusana etsii ohjeiden otsikoista ja sisällöstä. Klikkaa tulosta, niin ohje aukeaa muotoiltuna. Linkki toiseen ohjeeseen avaa sen sovelluksessa, verkkolinkki selaimessa.
- **← Takaisin** palaa edelliseen näkymään.

## Tiedostot

| Tiedosto | Sisältö |
|---|---|
| `main.py` | Käynnistys, lukee `.env`:n |
| `api_client.py` | API-kutsut (`requests`) |
| `main_window.py` | Pääikkuna: sivupalkki, sivujen vaihto, takaisin-historia, API-kutsut taustalla |
| `sidebar.py` | Sivupalkki: logo ja osiot |
| `style.py` | Värit, tyylitiedosto (QSS) ja ikonit |
| `search_page.py` | Asiakashaku ja laitehaku |
| `customer_page.py` | Asiakkaan näkymä |
| `guides_page.py` | Tukiohjeiden haku ja muotoiltu ohje |
| `laptop_page.py` | Kannettavan näkymä |
| `ticket_dialog.py` | Tiketin tiedot |
| `widgets.py` | Yhteiset osat: hakukenttä, kortit, linkit, taulukot, päivämäärät, tilojen suomennokset |
| `worker.py` | Taustasäie API-kutsuille |
