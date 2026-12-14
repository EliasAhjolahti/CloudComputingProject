# Asennus

Company Brain asennetaan kolmeen Debian 13 -konttiin. Jokaiselle kontille on oma asennusskripti. Skriptit voi ajaa uudelleen: ne ohittavat jo tehdyt vaiheet eivätkä poista dataa.

```
Desktop / selain ──▶ proxy: Nginx ──▶ api: Flask ──▶ db: MariaDB
                     10.0.3.116       10.0.3.117     10.0.3.118
```

| Kansio | Kontti | Mitä skripti tekee |
|---|---|---|
| [`db/`](db/) | db | Avaa MariaDB:n sisäverkkoon, luo tietokannan (vain jos sitä ei ole) ja API:n käyttäjän, joka saa yhdistää vain api-kontista |
| [`api/`](api/) | api | Kloonaa repon, asentaa Pythonin riippuvuudet, kirjoittaa `.env`-tiedoston ja käynnistää API:n systemd-palveluna |
| [`proxy/`](proxy/) | proxy | Pysäyttää Apachen, asentaa Nginxin ja ottaa käyttöön asetuksen, joka välittää `/api/`-pyynnöt API:lle |

Tarkemmat taustat ja selitykset: [`docs/deployment.md`](../docs/deployment.md).

## Ennen aloitusta

- SSH-yhteys kaikkiin kontteihin. Ohje pikanimien (`ssh db`, `ssh api`, `ssh proxy`) tekemiseen: [`docs/deployment.md`](../docs/deployment.md#ssh-yhteys-avaimella). SSH-osoitteet ja portit ovat kurssin ohjeissa.
- Kontin MariaDB:n root-salasana (kurssin ohjeissa).
- Keksi salasana API:n tietokantakäyttäjälle `company_api`. Sama salasana annetaan db- ja api-skriptille. Älä kirjoita sitä repoon.

Komennot ajetaan omalla koneella repon juuresta, ellei toisin mainita.

## Järjestys

Asenna tässä järjestyksessä, koska jokainen osa tarvitsee edellisen.

### 1. db

```powershell
scp db\schema.sql deploy\db\setup.sh db:/root/
ssh -t db "bash /root/setup.sh /root/schema.sql"
```

Skripti kysyy MariaDB:n root-salasanan ja `company_api`-käyttäjän uuden salasanan.

### 2. api

```powershell
scp deploy\api\install.sh api:/root/
ssh -t api "bash /root/install.sh"
```

Skripti kysyy `company_api`-salasanan, jos `.env`-tiedostoa ei vielä ole. Lopuksi se tarkistaa, että API vastaa ja saa yhteyden tietokantaan.

### 3. proxy

```powershell
scp deploy\proxy\install.sh deploy\proxy\company-brain.conf proxy:/root/
ssh proxy "bash /root/install.sh"
```

### 4. Sopimukset ja ohjeet tietokantaan

Tietokantaan tulee esimerkkidata `db/schema.sql`:stä. Sopimusten ja ohjeiden ajantasainen sisältö tuodaan `data/`-kansiosta api-kontissa:

```bash
cd /opt/company-brain
api/.venv/bin/python scripts/import_content.py
```

Uudessa asennuksessa migraatiota ei tarvita, koska `db/schema.sql` sisältää jo sen sarakkeet. Vanhaan tietokantaan ks. [`docs/deployment.md`](../docs/deployment.md#sopimukset-ja-ohjeet-10).

## Tarkistus

Avaa selaimessa proxy-kontin julkinen osoite (kurssin ohjeissa):

| Osoite | Odotettu tulos |
|---|---|
| `http://<proxy-osoite>/api/health` | `{"status":"ok"}` |
| `http://<proxy-osoite>/api/customers` | Asiakkaat JSONina |
| `http://<proxy-osoite>/api/guides` | Ohjeet JSONina |

Lisää tarkistuksia ja vianetsintä: [`docs/deployment.md`](../docs/deployment.md#tarkistus).

## Päivitys

Uusi versio otetaan käyttöön api-kontissa ajamalla `install.sh` uudelleen. Se hakee `main`-haaran uusimman version, päivittää riippuvuudet ja käynnistää API:n uudelleen. Proxy-kontin asetus päivitetään ajamalla vaiheen 3 komennot uudelleen.
