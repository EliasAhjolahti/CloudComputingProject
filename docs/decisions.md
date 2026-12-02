# Teknologiapäätökset

## Backend: Python + Flask

- Kevyt ja nopea pystyttää REST-API:ksi.
- Tiimi osaa Pythonia.
- Yhteys tietokantaan PyMySQL-kirjastolla.

## Asiakassovellus: desktop-sovellus, Python + PySide6

- Sama kieli kuin backendissä.
- `QTextBrowser` näyttää Markdown-ohjeet muotoiltuina ilman lisäkirjastoja (#12).
- Hakee datan API:sta HTTP:llä Nginxin kautta `requests`-kirjastolla. Sovellus ei ota yhteyttä tietokantaan suoraan.

## Tietokanta: MariaDB

- Skeema (`db/schema.sql`) on kirjoitettu MySQL/MariaDB-syntaksilla.
- Toimii phpMyAdminin kanssa, jolla skeema ja esimerkkidata tehtiin.

## Arkkitehtuuri

```
Desktop-sovellus (PySide6)
        │ HTTP
        ▼
Nginx, proxy-kontti (23016)
        │
        ▼
Flask-API, api-kontti (23017)
        │
        ▼
MariaDB, db-kontti (23018)
```

Tietokantaan saa ottaa yhteyden vain api-kontista.
