# Käyttöönotto

Järjestelmä toimii kolmessa kontissa. Kaikissa on valmiiksi asennettuna LAMP-pino (Debian, Apache, MariaDB, PHP 8.4).

> Tähän tiedostoon ei kirjoiteta salasanoja. Kontin root-salasana on kurssin ohjeissa, ja `company_api`-tietokantakäyttäjän salasana jaetaan tiimin kesken erikseen.

## Kontit

| Rooli | Hostname | Sisäinen IP | SSH | Web |
|---|---|---|---|---|
| proxy | harri-lamp-16 | 10.0.3.116 | `ssh root@vamk.net -p 23016` | http://vamk.net:33016 |
| api | harri-lamp-17 | 10.0.3.117 | `ssh root@vamk.net -p 23017` | http://vamk.net:33017 |
| db | harri-lamp-18 | 10.0.3.118 | `ssh root@vamk.net -p 23018` | http://vamk.net:33018 |

- Käyttöjärjestelmä: Debian GNU/Linux 13 (trixie) kaikissa konteissa, joten paketit asennetaan `apt`-komennolla.
- Web-portti (3301x) ohjautuu kontin porttiin 80.
- phpMyAdmin: `http://vamk.net:3301x/phpmyadmin/`. Proxy-kontissa se ei toimi, koska Apache on pysäytetty.

```
Desktop-sovellus ──HTTP──▶ proxy: Nginx ──▶ api: Flask ──▶ db: MariaDB
                           10.0.3.116        10.0.3.117     10.0.3.118
```

## SSH-yhteys avaimella

Avain tehdään kerran omalla koneella ja kopioidaan jokaiseen konttiin. Salasanalla kirjautuminen toimii edelleen.

```powershell
ssh-keygen -t ed25519
type $env:USERPROFILE\.ssh\id_ed25519.pub | ssh root@vamk.net -p 23016 "mkdir -p ~/.ssh && cat >> ~/.ssh/authorized_keys"
```

Kopiointi toistetaan porteille 23017 ja 23018. Käytä aina `>>`, ettei muiden avaimia korvata.

Pikanimet saa tiedostoon `~/.ssh/config`:

```
Host proxy
    HostName vamk.net
    Port 23016
    User root

Host api
    HostName vamk.net
    Port 23017
    User root

Host db
    HostName vamk.net
    Port 23018
    User root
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

- Nginx 1.26.3 on käynnissä ja näyttää oletussivun osoitteessa http://vamk.net:33016.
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
