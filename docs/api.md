# API

Flask-API api-kontissa. Asiakassovellus käyttää sitä Nginxin kautta: `http://<proxy-osoite>/api/...` (osoite kurssin ohjeissa).

- Kaikki reitit käyttävät `GET`-metodia eivätkä ota pyyntörunkoa.
- Onnistuneet vastaukset ovat JSONia (UTF-8), paitsi PDF-endpoint, joka palauttaa PDF-tiedoston.
- API ei tällä hetkellä vaadi tunnistautumista.
- Päivämäärät ovat ISO 8601 -muodossa: `2026-10-01` tai `2026-11-20T17:30:00`.
- Puuttuva arvo on `null`.
- API palauttaa `404`-virheet JSONina muodossa `{"error": "viesti"}`.
- Muut virhetilat, kuten `405` ja `500`, ovat Flaskin oletusvastauksia eivätkä välttämättä JSON-muotoisia.

| Metodi | Polku | Kuvaus |
|---|---|---|
| GET | `/api/health` | Onko API käynnissä |
| GET | `/api/customers?q=` | Asiakashaku nimellä tai tunnuksella |
| GET | `/api/customers/{customerId}` | Asiakas, kannettavat, sopimukset ja tiketit |
| GET | `/api/laptops/{deviceId}` | Kannettava ja sen omistaja |
| GET | `/api/laptops/{deviceId}/tickets` | Kannettavan tiketit |
| GET | `/api/agreements/{agreementId}/pdf` | Sopimuksen PDF-tiedosto |
| GET | `/api/guides?q=` | Ohjeiden haku |
| GET | `/api/guides/{guideId}` | Yksi ohje Markdownina (numero tai tunniste) |

Polkuparametrit:

| Parametri | Tyyppi | Kuvaus |
|---|---|---|
| `customerId` | Merkkijono | Asiakkaan tunnus, esimerkiksi `CUST-002` |
| `deviceId` | Merkkijono | Kannettavan tunnus, esimerkiksi `LT-1042` |
| `agreementId` | Merkkijono | Sopimuksen tunnus, esimerkiksi `AGR-001-2026` |
| `guideId` | Kokonaisluku | Ohjeen tietokantatunnus, esimerkiksi `1` |

---

## GET /api/health

Palauttaa `200 OK`, kun API on käynnissä. Ei käytä tietokantaa.

```json
{"status": "ok"}
```

---

## GET /api/customers

Hakee asiakkaita nimen tai tunnuksen osalla. Kirjainkoolla ei ole väliä. Tulokset nimen mukaan aakkosjärjestyksessä, enintään 50.

| Parametri | Pakollinen | Kuvaus |
|---|---|---|
| `q` | Ei | Hakusana. Tyhjä tai puuttuva palauttaa kaikki asiakkaat. |

Esimerkki: `GET /api/customers?q=quay`

Vastaus: `200 OK`

```json
[
  {
    "customer_id": "CUST-002",
    "organisation_name": "West Quay Accounting",
    "support_email": "it@westquay.example",
    "site": "Central Office"
  }
]
```

Ei osumia: `[]` (tilakoodi `200`).

---

## GET /api/customers/{customerId}

Yksi asiakas sekä hänen kannettavansa, sopimuksensa ja tikettinsä.

- `{customerId}` on pakollinen asiakastunnus.
- `laptops`: laitetunnuksen mukaan järjestettynä
- `agreements`: alkupäivän mukaan järjestettynä. `active` on `true`, jos tämä päivä on sopimuksen voimassaoloajalla. `loan_laptop` on `true`, jos sopimukseen sisältyy lainakone.
- `tickets`: uusin ensin. `device_id` on `null`, jos tiketti ei liity laitteeseen.

Esimerkki: `GET /api/customers/CUST-002` (listat lyhennetty)

```json
{
  "customer_id": "CUST-002",
  "organisation_name": "West Quay Accounting",
  "support_email": "it@westquay.example",
  "site": "Central Office",
  "laptops": [
    {
      "device_id": "LT-1042",
      "customer_id": "CUST-002",
      "manufacturer": "Dell",
      "model": "Latitude 5450",
      "serial_number": "EI-SAMPLE-1042",
      "operating_system": "Windows 11 Pro",
      "site": "Central Office",
      "status": "in_repair"
    }
  ],
  "agreements": [
    {
      "agreement_id": "AGR-002-2026B",
      "customer_id": "CUST-002",
      "title": "Premium IT support",
      "support_plan": "Premium",
      "valid_from": "2026-10-01",
      "valid_until": "2027-09-30",
      "loan_laptop": true,
      "active": true
    }
  ],
  "tickets": [
    {
      "ticket_id": "HD-230",
      "customer_id": "CUST-002",
      "device_id": "LT-1042",
      "opened_at": "2026-11-20T17:30:00",
      "title": "Laptop fails on Friday evening",
      "description": "Laptop stays off with an approved charger connected directly. ...",
      "status": "open",
      "resolution": null
    }
  ]
}
```

| Tilakoodi | Milloin |
|---|---|
| `200` | Asiakas löytyi |
| `404` | `{"error": "Asiakasta CUST-999 ei löydy"}` |

---

## GET /api/laptops/{deviceId}

Yksi kannettava ja sen omistava asiakas (`owner`).

`{deviceId}` on pakollinen laitetunnus.

Esimerkki: `GET /api/laptops/LT-1042`

```json
{
  "device_id": "LT-1042",
  "customer_id": "CUST-002",
  "manufacturer": "Dell",
  "model": "Latitude 5450",
  "serial_number": "EI-SAMPLE-1042",
  "operating_system": "Windows 11 Pro",
  "site": "Central Office",
  "status": "in_repair",
  "owner": {
    "customer_id": "CUST-002",
    "organisation_name": "West Quay Accounting",
    "support_email": "it@westquay.example",
    "site": "Central Office"
  }
}
```

Esimerkkidatan `status`-arvoja ovat `active`, `in_repair` ja `retired`.

| Tilakoodi | Milloin |
|---|---|
| `200` | Kannettava löytyi |
| `404` | `{"error": "Kannettavaa LT-9999 ei löydy"}` |

---

## GET /api/laptops/{deviceId}/tickets

Kannettavan tiketit uusin ensin. Kentät ovat samat kuin asiakkaan `tickets`-listassa.

`{deviceId}` on pakollinen laitetunnus.

Esimerkki: `GET /api/laptops/LT-1042/tickets`

Vastaus: `200 OK`

```json
[
  {
    "ticket_id": "HD-230",
    "customer_id": "CUST-002",
    "device_id": "LT-1042",
    "opened_at": "2026-11-20T17:30:00",
    "title": "Laptop fails on Friday evening",
    "description": "Laptop stays off with an approved charger connected directly. Customer needs a loan laptop for Monday morning. No loan unit has been allocated.",
    "status": "open",
    "resolution": null
  },
  {
    "ticket_id": "HD-218",
    "customer_id": "CUST-002",
    "device_id": "LT-1042",
    "opened_at": "2026-11-13T14:05:00",
    "title": "Laptop will not start",
    "description": "No startup screen and no charging light when docked.",
    "status": "resolved",
    "resolution": "Tested with an approved charger directly. The laptop charged and started. A replacement dock cable resolved the original issue."
  }
]
```

| Tilakoodi | Milloin |
|---|---|
| `200` | Kannettava löytyi. Lista voi olla tyhjä `[]`, jos tikettejä ei ole. |
| `404` | `{"error": "Kannettavaa LT-9999 ei löydy"}` |

---

## GET /api/agreements/{agreementId}/pdf

Palauttaa sopimuksen PDF-tiedoston. `{agreementId}` on pakollinen sopimustunnus. Vastaus on PDF-binaaridataa (`Content-Type: application/pdf`), ei JSONia. Tiedosto näytetään selaimessa suoraan (`Content-Disposition: inline`); tallennettaessa tiedostonimi on `{agreementId}.pdf`.

API etsii tiedoston tietokannan `agreements.pdf_path`-polusta. Polku on suhteessa `DATA_DIR`-hakemistoon, joka oletuksena on repositorion `data/`-kansio. Asetusta voi muuttaa api-kontissa ympäristömuuttujalla `DATA_DIR`. Esimerkiksi `agreements/agr-001-2026.pdf` tarkoittaa tiedostoa `data/agreements/agr-001-2026.pdf`, kun oletushakemisto on käytössä. Jos sopimusta tai PDF-tiedostoa ei löydy, API palauttaa alla kuvatun `404`-virheen.

Esimerkki: `GET /api/agreements/AGR-001-2026/pdf`

Onnistunut vastaus: `200 OK` ja PDF-tiedosto.

| Tilakoodi | Milloin |
|---|---|
| `200` | PDF-tiedosto (`Content-Type: application/pdf`) |
| `404` | `{"error": "Sopimusta AGR-999 ei löydy"}` |
| `404` | `{"error": "Sopimuksen AGR-001-2026 PDF-tiedostoa ei löydy"}`: sopimus on tietokannassa, mutta tiedosto puuttuu |

Sopimusten tunnukset saa asiakkaan tiedoista: `GET /api/customers/{customerId}` → `agreements[].agreement_id`.

---

## GET /api/guides

Hakee ohjeita otsikosta ja sisällöstä. Kirjainkoolla ei ole väliä, ja väliviiva ja välilyönti vastaavat toisiaan: `after hours` löytää myös otsikon "After-hours support". Tulokset otsikon mukaan aakkosjärjestyksessä, enintään 50. Lista ei sisällä ohjeen tekstiä: hae se `GET /api/guides/{guideId}`.

| Parametri | Pakollinen | Kuvaus |
|---|---|---|
| `q` | Ei | Hakusana. Tyhjä tai puuttuva palauttaa kaikki ohjeet. |

Esimerkki: `GET /api/guides?q=office`

Vastaus: `200 OK`

```json
[
  {
    "guide_id": 5,
    "title": "Loan device policy",
    "updated_at": "2026-12-11T20:40:27"
  }
]
```

Ei osumia: `[]` (tilakoodi `200`).

---

## GET /api/guides/{guideId}

Yksi ohje ja sen nykyinen sisältö Markdownina (`content_md`). `guideId` on ohjeen numero (`5`) tai tunniste (`loan-device-policy`).

Esimerkki: `GET /api/guides/5` (sisältö lyhennetty)

```json
{
  "guide_id": 5,
  "title": "Loan device policy",
  "updated_at": "2026-12-11T20:40:27",
  "content_md": "# Loan device policy\n\n## Eligibility and stock\n\n- Check the customer's current support agreement before offering a loan laptop.\n- ..."
}
```

Desktop-sovellus näyttää sisällön muotoiltuna (`client/guides_page.py`). Ohjeiden väliset linkit ovat muotoa `loan-device-policy.md`: tiedostonimi ilman `.md`-päätettä on ohjeen tunniste (`guides.slug`), jolla linkin ohjeen voi hakea: `GET /api/guides/loan-device-policy`. Ohjeet tuodaan tiedostoista `data/guides/*.md`, ks. `docs/deployment.md`.

| Tilakoodi | Milloin |
|---|---|
| `200` | Ohje löytyi |
| `404` | `{"error": "Ohjetta 99 ei löydy"}` |
