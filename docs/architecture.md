# Arkkitehtuuri

Company Brain on tukihenkilön työkalu. Desktop-sovelluksella haetaan asiakkaita, kannettavia, tikettejä, sopimuksia ja tukiohjeita. Data tulee tietokannasta REST-rajapinnan kautta.

```
Desktop-sovellus ──HTTP──▶ proxy: Nginx ──▶ api: Flask ──▶ db: MariaDB
(oma kone)                 10.0.3.116        10.0.3.117     10.0.3.118
```

Jokainen osa puhuu vain viereisensä kanssa. Sovellus ei ota yhteyttä tietokantaan suoraan, ja tietokantaan pääsee vain api-kontista.

## Mitä missäkin ajetaan

| Osa | Missä | Mitä tekee | Koodi |
|---|---|---|---|
| Asiakassovellus | tukihenkilön kone | PySide6-käyttöliittymä. Hakee datan API:sta, API-kutsut ajetaan taustasäikeessä, ettei ikkuna jäädy. | `client/` |
| Proxy | proxy-kontti | Nginx. Välittää polun `/api/` Flask-API:lle, muut polut palauttavat 404. | `deploy/proxy/` |
| API | api-kontti | Flask gunicornilla systemd-palveluna. Hakee datan tietokannasta ja palauttaa JSONia. Lukee myös sopimusten PDF:t `data/`-kansiosta. | `api/`, `deploy/api/` |
| Tietokanta | db-kontti | MariaDB, tietokanta `company_brain`. | `db/` |

Taulut: `customers`, `laptops`, `agreements`, `tickets` ja `guides`. Asiakkaalla on laitteita, sopimuksia ja tikettejä. Tiketti voi liittyä laitteeseen. Ohjeet ovat erillinen taulu.

## Miten osat kommunikoivat

Esimerkki: tukihenkilö avaa asiakkaan näkymän.

1. Sovellus lähettää `GET /api/customers/CUST-002` proxyn osoitteeseen (HTTP).
2. Nginx välittää pyynnön Flask-API:lle.
3. API kysyy tietokannasta asiakkaan, laitteet, sopimukset ja tiketit (SQL, käyttäjä `company_api`).
4. Vastaus kulkee samaa reittiä takaisin JSONina, ja sovellus piirtää näkymän.

Virheet palautuvat muodossa `{"error": "viesti"}`, ja sovellus näyttää viestin käyttäjälle. Rajapinnan endpointit: [api.md](api.md).

## Ohjeet ja sopimukset

- Tukiohjeet ovat repossa Markdown-tiedostoina (`data/guides/`), ja sopimusten tiedot CSV-tiedostona (`data/agreements/`).
- Skripti `scripts/import_content.py` tuo ne tietokantaan. Sen voi ajaa uudelleen turvallisesti, koska se päivittää rivit eikä luo kaksoiskappaleita.
- Sopimusten PDF:t eivät mene tietokantaan. API lukee ne suoraan repon `data/`-kansiosta, joten api-kontissa `git pull` riittää.

## Turvallisuus

- Tietokantakäyttäjä `company_api` saa yhdistää vain api-kontista (`10.0.3.117`) ja vain `company_brain`-kantaan.
- Salasanat ovat `.env`-tiedostoissa, jotka eivät ole gitissä.

## Rajoitukset

- Yhteys sovelluksesta proxyyn on salaamaton HTTP.
- API:ssa ei ole käyttäjätunnistusta. Se tarjoaa vain lukuoperaatioita (`GET`).
- Sovelluksessa PDF-painike, Tukiohjeet ja Kysy eivät ole vielä käytössä, vaikka API tukee PDF:iä ja ohjeita.
