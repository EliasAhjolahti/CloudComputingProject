# Käyttöönotto

Järjestelmä toimii kolmessa kontissa. Kaikissa on valmiiksi asennettuna LAMP-pino (Debian, Apache, MariaDB, PHP 8.4). Asiakassovellus ajetaan tukihenkilön omalla koneella. Järjestelmän rakenne: [architecture.md](architecture.md).

Uusi asennus tehdään osioiden järjestyksessä: db → api → sopimukset ja ohjeet (tuonti) → proxy → asiakassovellus.

> **Pika-asennus:** jokaiselle kontille on asennusskripti, ks. [`deploy/README.md`](../deploy/README.md). Tämä dokumentti selittää, mitä skriptit tekevät ja miten samat vaiheet tehdään käsin.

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

## db (10.0.3.118)

- MariaDB 11.8.9.
- Tietokanta `company_brain` luotiin alun perin phpMyAdminissa tiedostosta `db/schema.sql`. Siinä on taulut `agreements`, `customers`, `guides`, `laptops` ja `tickets` sekä esimerkkidata.
- Root kirjautuu vain kontin sisältä: `mysql -p`.

> `db/schema.sql` ei luo eikä poista tietokantaa. Se luo vain puuttuvat taulut ja lisää puuttuvat esimerkkirivit, joten sen uudelleenajo on turvallista. Uudessa asennuksessa [`deploy/db/setup.sh`](../deploy/db/setup.sh) luo tietokannan ja ajaa `schema.sql`:n siihen.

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

## api (10.0.3.117)

Flask-API ajetaan gunicornilla systemd-palveluna `company-brain-api`:

- Koodi: `/opt/company-brain` (klooni tästä reposta), API kansiossa `api/`
- Python-ympäristö: `/opt/company-brain/api/.venv`
- Kuuntelee vain sisäverkkoa: `10.0.3.117:5000`, 2 työprosessia
- Ajetaan `www-data`-käyttäjänä, ei rootina
- Käynnistyy kontin käynnistyessä ja uudelleen, jos se kaatuu
- Palvelun määrittely: [`deploy/api/company-brain-api.service`](../deploy/api/company-brain-api.service)

### Asennus

```bash
apt update
apt install -y git python3-venv curl
git clone https://github.com/EliasAhjolahti/CloudComputingProject.git /opt/company-brain
cd /opt/company-brain/api
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env
nano .env
```

Kirjoita `.env`-tiedostoon `company_api`-käyttäjän salasana riville `DB_PASSWORD=`. Muut arvot ovat valmiina [`api/.env.example`](../api/.env.example):ssa. Rajaa tiedoston lukuoikeus ja käynnistä palvelu:

```bash
chown root:www-data .env && chmod 640 .env
cp /opt/company-brain/deploy/api/company-brain-api.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now company-brain-api
```

`chmod 640`: vain root voi muokata tiedostoa, ja vain palvelu (`www-data`) voi lukea sen. `.env` ei ole gitissä.

### Uuden version päivitys

Kun muutokset on mergattu `main`-haaraan:

```bash
cd /opt/company-brain
git switch main
git pull
systemctl restart company-brain-api
```

Jos `requirements.txt` muuttui, asenna riippuvuudet ennen uudelleenkäynnistystä:

```bash
/opt/company-brain/api/.venv/bin/pip install -r /opt/company-brain/api/requirements.txt
```

Sopimusten PDF:t (`data/agreements/`) tulevat samalla `git pull`:lla.

**Haaran testaaminen ennen mergeä:** `git fetch`, `git switch <haara>` ja `systemctl restart company-brain-api`. Palauta kontti testin jälkeen `main`-haaraan samoilla komennoilla.

## Sopimukset ja ohjeet (#10)

- Sopimus-PDF:t: `data/agreements/*.pdf`. Tiedot (asiakas, nimi, voimassaolo, lainakone kyllä/ei, PDF-polku): `data/agreements/agreements.csv`.
- Ohjeet: `data/guides/*.md`. Tiedoston nimi ilman `.md`-päätettä on ohjeen tunniste (`guides.slug`), ja ohjeiden väliset linkit viittaavat tiedostonimiin, esim. `[Loan device policy](loan-device-policy.md)`.
- API lukee PDF:t repon `data/`-kansiosta, joten api-kontissa `git pull` tuo uudet PDF:t.

Tuonti tietokantaan:

1. **Vain jos tietokanta on luotu `schema.sql`:n vanhalla versiolla:** aja `db/migrations/001_loan_laptop_and_guide_slug.sql` phpMyAdminissa (SQL-välilehti). Se lisää sarakkeet `agreements.loan_laptop` ja `guides.slug`. Uusi `schema.sql` sisältää ne jo. `company_api`-käyttäjällä ei ole ALTER-oikeutta.
2. **Ensimmäisellä kerralla ja aina kun sopimuksia tai ohjeita muutetaan:** aja api-kontissa (tai omalla koneella SSH-tunnelin kautta) api:n virtuaaliympäristön Pythonilla, koska `PyMySQL` ja `python-dotenv` ovat siinä:

```bash
cd /opt/company-brain
api/.venv/bin/python scripts/import_content.py
```

Skripti käyttää `api/.env`-tiedoston tietokanta-asetuksia. Uudelleenajo päivittää olemassa olevat rivit eikä luo kaksoiskappaleita. `--dry-run` tarkistaa tiedostot kirjoittamatta tietokantaan. Vain ohjeet, joiden front matterissa on `status: published`, tuodaan.

## Koko datan lataus (load_data.py)

`scripts/load_data.py` lataa kaikki taulut `data/`-kansion tiedostoista. Se on vaihtoehto `schema.sql`:n esimerkkidatalle. Sopimusten lainakonetieto ja ohjeiden tunnisteet (`slug`) tuodaan silti `import_content.py`:llä (ks. yllä), koska `data/agreements.csv`:ssä ei ole `loan_laptop`-saraketta.

### Vaatimukset

- MySQL-palvelin, jossa on tietokanta `company_brain`
- `api/.env` täytettynä (kopioi `api/.env.example`): `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD` ja tarvittaessa `DB_NAME` (oletus `company_brain`)
- Riippuvuudet: `pip install -r api/requirements.txt` (tarvitaan `pymysql` ja `python-dotenv`)

### 1. Tietokannan luonti (kerran, admin-tunnuksilla)

Latausskripti ei luo eikä poista tietokantaa. Uudessa asennuksessa `deploy/db/setup.sh` luo sen. Käsin sama tehdään rootilla db-kontissa:

```sql
CREATE DATABASE IF NOT EXISTS company_brain
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;
```

Skripti ajaa `schema.sql`:n `CREATE TABLE IF NOT EXISTS` -lauseet, joten `company_api` tarvitsee lisäksi CREATE-oikeuden. Käyttäjä on rajattu api-konttiin samoin kuin yllä, ei `'%'`, joka sallisi yhteyden mistä tahansa:

```sql
GRANT CREATE ON company_brain.* TO 'company_api'@'10.0.3.117';
```

### 2. Taulujen luonti ja datan lataus

Api-kontissa:

```bash
cd /opt/company-brain
api/.venv/bin/python scripts/load_data.py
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

## proxy (10.0.3.116)

Apache pysäytettiin, jotta Nginx saa portin 80:

```bash
systemctl stop apache2
systemctl disable apache2
apt update
apt install -y nginx
```

### Reverse proxy

Asetus: [`deploy/proxy/company-brain.conf`](../deploy/proxy/company-brain.conf)

| Polku | Toiminta |
|---|---|
| `/api/` | Välitetään sellaisenaan Flask-API:lle osoitteeseen `10.0.3.117:5000` |
| muut | Web frontendin tiedostot hakemistosta `/var/www/company-brain`, muuten `404` |

Asennus (asetustiedosto kopioidaan omalta koneelta repon juuresta):

```powershell
scp deploy\proxy\company-brain.conf proxy:/etc/nginx/sites-available/
```

Proxy-kontissa:

```bash
ln -s /etc/nginx/sites-available/company-brain.conf /etc/nginx/sites-enabled/
rm /etc/nginx/sites-enabled/default
nginx -t && systemctl reload nginx
```

`nginx -t` tarkistaa asetukset ennen käyttöönottoa. `reload` lukee ne uudelleen katkaisematta käynnissä olevia yhteyksiä.

### Web frontend

- Nginx palvelee selainkäyttöliittymän tiedostot hakemistosta `/var/www/company-brain` ja välittää `/api/`-pyynnöt Flaskille.
- Ota käyttöliittymä käyttöön kopioimalla `web`-hakemiston sisältö proxy-kontissa hakemistoon `/var/www/company-brain` ja asentamalla `deploy/proxy/company-brain.conf` Nginxin sivuasetukseksi. Tarkista asetus ja lataa Nginx uudelleen komennoilla `nginx -t && systemctl reload nginx`.
- Avaa proxy-kontin julkinen osoite selaimessa. Käyttöliittymä käyttää saman osoitteen `/api/`-polkua, joten erillistä API-osoitteen asetusta tai CORS-määritystä ei tarvita.

## Asiakassovellus

Asiakassovellus ajetaan omalla koneella (Python tarvitaan), ei konteissa. Ohjeet ovat myös tiedostossa [`client/README.md`](../client/README.md).

```powershell
cd client
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Kirjoita `client/.env`-tiedostoon proxy-kontin osoite (kurssin ohjeissa):

```
API_BASE_URL=http://<proxy-osoite>
```

Käynnistä sovellus:

```powershell
python main.py
```

Ilman `.env`-tiedostoa sovellus käyttää osoitetta `http://localhost:5000` (paikallinen Flask). Jos `client/requirements.txt` muuttuu, aja `pip install -r requirements.txt` uudelleen.

## Tarkistus

| Mitä | Missä | Komento | Odotettu tulos |
|---|---|---|---|
| API käynnissä | api | `systemctl status company-brain-api --no-pager` | `active (running)` |
| API vastaa suoraan | api | `curl http://10.0.3.117:5000/api/health` | `{"status":"ok"}` |
| API vastaa Nginxin kautta | selain | `http://<proxy-osoite>/api/health` | `{"status":"ok"}` |
| API saa dataa kannasta | selain | `http://<proxy-osoite>/api/customers` | 3 asiakasta JSONina |
| Ohjeet tuotu | selain | `http://<proxy-osoite>/api/guides` | lista ohjeista |
| Web frontend | selain | `http://<proxy-osoite>/` | Company Brain -sivu aukeaa |
| Nginxin asetukset | proxy | `nginx -t` | `syntax is ok`, `test is successful` |
| Asiakassovellus | oma kone | `python main.py` | asiakaslista latautuu |
| Kanta rajattu | proxy | `mysql -h 10.0.3.118 -u company_api -p company_brain` | `ERROR 1130 ... not allowed` |

## Vianetsintä

| Oire | Tarkista |
|---|---|
| Selain näyttää Nginxin `502 Bad Gateway` | API ei ole käynnissä: `systemctl status company-brain-api` api-kontissa |
| API ei käynnisty | Lokit: `journalctl -u company-brain-api -n 50 --no-pager` |
| API palauttaa virheen 500 | Tietokantayhteys: tarkista `.env` ja testaa `mysql`-komennolla api-kontista (ks. yllä) |
| Uusi endpoint palauttaa 404 | Kontti on väärässä haarassa tai ei päivitetty: `git -C /opt/company-brain status` |
| `/api/guides` palauttaa `[]` | Ohjeita ei ole tuotu: aja tuontiskripti (ks. Sopimukset ja ohjeet) |
| Sovellus: `API-yhteys epäonnistui` | Tarkista `API_BASE_URL` tiedostossa `client/.env` ja että proxy vastaa selaimessa |