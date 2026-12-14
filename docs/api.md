# API

Flask-API api-kontissa. Asiakassovellus käyttää sitä Nginxin kautta: `http://<proxy-osoite>/api/...` (osoite kurssin ohjeissa).

- Vastaukset ovat JSONia (UTF-8), paitsi PDF-endpoint, joka palauttaa PDF-tiedoston.
- Päivämäärät ovat ISO 8601 -muodossa: `2026-10-01` tai `2026-11-20T17:30:00`.
- Puuttuva arvo on `null`.
- Virheet palautetaan muodossa `{"error": "viesti"}` ja sopivalla HTTP-tilakoodilla.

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

---

## GET /api/health

Palauttaa `200`, kun API on käynnissä. Ei käytä tietokantaa.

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

- `laptops`: laitetunnuksen mukaan järjestettynä
- `agreements`: alkupäivän mukaan järjestettynä. `active` on `true`, jos tämä päivä on sopimuksen voimassaoloajalla.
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

`status` on yksi arvoista `active`, `in_repair` tai `retired`.

| Tilakoodi | Milloin |
|---|---|
| `200` | Kannettava löytyi |
| `404` | `{"error": "Kannettavaa LT-9999 ei löydy"}` |

---

## GET /api/laptops/{deviceId}/tickets

Kannettavan tiketit uusin ensin. Kentät ovat samat kuin asiakkaan `tickets`-listassa.

Esimerkki: `GET /api/laptops/LT-1042/tickets` palauttaa tiketit `HD-230` ja `HD-218`.

| Tilakoodi | Milloin |
|---|---|
| `200` | Kannettava löytyi. Lista voi olla tyhjä `[]`, jos tikettejä ei ole. |
| `404` | `{"error": "Kannettavaa LT-9999 ei löydy"}` |

---

## GET /api/agreements/{agreementId}/pdf

Sopimuksen PDF-tiedosto. Selain ja sovellus näyttävät sen suoraan (`Content-Disposition: inline`), ja tallennettaessa tiedostonimi on `{agreementId}.pdf`.

PDF:t ovat repossa kansiossa `data/agreements/`. Tietokannan sarake `agreements.pdf_path` on polku suhteessa `data/`-kansioon, esim. `agreements/agr-001-2026.pdf`. Api-kontissa `git pull` tuo uudet PDF:t, eikä niitä tarvitse kopioida erikseen.

Esimerkki: `GET /api/agreements/AGR-001-2026/pdf`

| Tilakoodi | Milloin |
|---|---|
| `200` | PDF-tiedosto (`Content-Type: application/pdf`) |
| `404` | `{"error": "Sopimusta AGR-999 ei löydy"}` |
| `404` | `{"error": "Sopimuksen AGR-001-2026 PDF-tiedostoa ei löydy"}`: sopimus on tietokannassa, mutta tiedosto puuttuu |

Sopimusten tunnukset saa asiakkaan tiedoista: `GET /api/customers/{customerId}` → `agreements[].agreement_id`.

---

## GET /api/guides

Hakee ohjeita otsikosta ja sisällöstä. Kirjainkoolla ei ole väliä. Tulokset otsikon mukaan aakkosjärjestyksessä, enintään 50. Lista ei sisällä ohjeen tekstiä: hae se `GET /api/guides/{guideId}`.

| Parametri | Pakollinen | Kuvaus |
|---|---|---|
| `q` | Ei | Hakusana. Tyhjä tai puuttuva palauttaa kaikki ohjeet. |

Esimerkki: `GET /api/guides?q=office`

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
