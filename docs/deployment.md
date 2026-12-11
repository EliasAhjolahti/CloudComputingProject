# Käyttöönotto

Järjestelmä toimii kolmessa kontissa. Kaikissa on valmiiksi asennettuna LAMP-pino (Debian, Apache, MariaDB, PHP 8.4).

> Tähän julkiseen repoon ei kirjoiteta salasanoja eikä julkisia osoitteita. SSH-osoitteet, julkiset web-osoitteet, portit ja kontin root-salasana ovat kurssin ohjeissa, ja `company_api`-tietokantakäyttäjän salasana jaetaan tiimin kesken erikseen.

## Kontit

| Rooli | Hostname | Sisäinen IP |
|---|---|---|
| proxy | harri-lamp-16 | 10.0.3.116 |
| api | harri-lamp-17 | 10.0.3.117 |
| db | harri-lamp-18 | 10.0.3.118 |

- Käyttöjärjestelmä: Debian GNU/Linux 13 (trixie) kaikissa konteissa, joten paketit asennetaan `apt`-komennolla.
- Jokaisella kontilla on oma julkinen web-osoite, joka ohjautuu kontin porttiin 80.
- Tietokantaa hallitaan db-kontin phpMyAdminilla (osoite kurssin ohjeissa). Proxy-kontissa phpMyAdmin ei toimi, koska Apache on pysäytetty.

```
Desktop-sovellus ──HTTP──▶ proxy: Nginx ──▶ api: Flask ──▶ db: MariaDB
                           10.0.3.116        10.0.3.117     10.0.3.118
```

## SSH-yhteys avaimella

Avain tehdään kerran omalla koneella ja kopioidaan jokaiseen konttiin. Salasanalla kirjautuminen toimii edelleen.

Korvaa `<käyttäjä>`, `<osoite>` ja `<portti>` kurssin ohjeiden tiedoilla.

```powershell
ssh-keygen -t ed25519
type $env:USERPROFILE\.ssh\id_ed25519.pub | ssh <käyttäjä>@<osoite> -p <portti> "mkdir -p ~/.ssh && cat >> ~/.ssh/authorized_keys"
```

Kopiointi toistetaan jokaisen kontin portille. Käytä aina `>>`, ettei muiden avaimia korvata.

Pikanimet saa tiedostoon `~/.ssh/config`:

```
Host proxy
    HostName <osoite>
    Port <proxy-kontin portti>
    User <käyttäjä>

Host api
    HostName <osoite>
    Port <api-kontin portti>
    User <käyttäjä>

Host db
    HostName <osoite>
    Port <db-kontin portti>
    User <käyttäjä>
```

Tämän jälkeen yhteys avautuu komennoilla `ssh proxy`, `ssh api` ja `ssh db`.

## proxy (10.0.3.116)

Apache pysäytettiin, jotta Nginx saa portin 80:

```bash
systemctl stop apache2
systemctl disable apache2
apt update
apt install -y nginx
```

- Nginx 1.26.3 on käynnissä ja näyttää oletussivun proxy-kontin julkisessa osoitteessa (`http://<proxy-osoite>/`).
- **Kesken:** reverse proxy -asetus (`/api/` → `http://10.0.3.117:<flask-portti>`) tehdään, kun Flask-API on valmis (#6).

## api (10.0.3.117)

- Kontti on vielä alkuperäisessä tilassa. Flask-API asennetaan tähän #6:ssa.
- MariaDB-asiakasohjelmalla voi testata tietokantayhteyden:

```bash
mysql -h 10.0.3.118 -u company_api -p company_brain -e "SELECT * FROM customers;"
```

## db (10.0.3.118)

- MariaDB 11.8.9.
- Tietokanta `company_brain` on luotu phpMyAdminissa tiedostosta `db/schema.sql`. Siinä on taulut `agreements`, `customers`, `guides`, `laptops` ja `tickets` sekä esimerkkidata.
- Root kirjautuu vain kontin sisältä: `mysql -p`.

> `db/schema.sql` alkaa rivillä `DROP DATABASE IF EXISTS company_brain`. Sen uudelleenajo poistaa kaiken tietokannassa olevan datan.

### API:n tietokantakäyttäjä

API käyttää omaa käyttäjää, joka saa yhdistää vain api-kontista ja vain `company_brain`-tietokantaan:

```sql
CREATE USER 'company_api'@'10.0.3.117' IDENTIFIED BY '<salasana>';
GRANT SELECT, INSERT, UPDATE, DELETE ON company_brain.* TO 'company_api'@'10.0.3.117';
FLUSH PRIVILEGES;
```

### Verkkoyhteydet

MariaDB kuunteli oletuksena vain osoitetta 127.0.0.1. Asetus muutettiin tiedostoon `/etc/mysql/mariadb.conf.d/50-server.cnf`:

```bash
sed -i 's/^bind-address.*/bind-address = 0.0.0.0/' /etc/mysql/mariadb.conf.d/50-server.cnf
systemctl restart mariadb
```

Arvo `0.0.0.0` pitää myös paikalliset yhteydet (phpMyAdmin) toiminnassa. Pääsy on rajattu käyttäjätasolla: `company_api` vain osoitteesta 10.0.3.117 ja root vain paikallisesti.

Testattu:

| Mistä | Tulos |
|---|---|
| api (10.0.3.117) | Yhteys toimii |
| proxy (10.0.3.116) | `ERROR 1130: Host '10.0.3.116' is not allowed to connect` |

## Tietokannan alustus ja datan lataus

### Vaatimukset

- MySQL-palvelin, jossa on tietokanta `company_brain`
- `api/.env` täytettynä (kopioi `api/.env.example`): `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD` ja tarvittaessa `DB_NAME` (oletus `company_brain`)
- Riippuvuudet: `pip install -r api/requirements.txt` (tarvitaan `pymysql` ja `python-dotenv`)

### 1. Tietokannan luonti (kerran, admin-tunnuksilla)

Latausskripti ei luo eikä poista tietokantaa, joten `company_api`-käyttäjälle ei tarvita `CREATE DATABASE`- tai `DROP`-oikeuksia. Aja kerran esimerkiksi rootilla:

```sql
CREATE DATABASE IF NOT EXISTS company_brain
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

GRANT SELECT, INSERT, UPDATE, CREATE ON company_brain.* TO 'company_api'@'%';
```

### 2. Taulujen luonti ja datan lataus

Projektin juuresta:

```bash
python scripts/load_data.py
```

Skripti luo puuttuvat taulut (`db/schema.sql`), lukee datan `data/`-kansiosta ja lisää uudet rivit tai päivittää olemassa olevat (`INSERT ... ON DUPLICATE KEY UPDATE`). Sen voi ajaa monta kertaa: tuplariveja ei synny, eikä mitään poisteta. Data-tiedostoista poistetut rivit eivät kuitenkaan poistu kannasta.

### Datatiedostot

| Tiedosto | Taulu |
|---|---|
| `data/customers.csv` | `customers` |
| `data/laptops.csv` | `laptops` |
| `data/agreements.csv` | `agreements` |
| `data/tickets.json` | `tickets` |
| `data/guides/*.md` | `guides` |

- Tiedoston nimi on taulun nimi, ja sarakkeiden nimet vastaavat taulun sarakkeita.
- Tyhjä CSV-kenttä tallennetaan NULL-arvona. JSON:ssa käytetään `null`.
- Tukiohjeen otsikko luetaan md-tiedoston alun front matterista (`---`, `title: ...`, `---`). Otsikko on ohjeen avain, joten otsikon vaihto luo uuden rivin.

### Jos tietokanta on luotu vanhalla skeemalla

Aiempi `schema.sql` loi `guides`-taululle ei uniikkia avainta. Lisää se kerran käsin:

```sql
ALTER TABLE guides ADD UNIQUE KEY uq_guides_title (title);
```