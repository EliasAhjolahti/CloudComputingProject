-- Issue #10: sopimuksen lainakonetieto ja ohjeiden tunniste (slug).
--
-- Aja kerran olemassa olevaan tietokantaan phpMyAdminissa (SQL-välilehti)
-- tai db-kontissa: mysql -p company_brain < 001_loan_laptop_and_guide_slug.sql
-- company_api-käyttäjällä ei ole ALTER-oikeutta, joten tätä ei voi ajaa API:n tunnuksilla.
-- IF NOT EXISTS: uudelleenajo ei tee mitään eikä anna virhettä.
-- Uusi asennus db/schema.sql:stä sisältää nämä sarakkeet jo.

USE company_brain;

-- Sisältyykö sopimukseen lainakone (kyllä/ei). Arvot tuo scripts/import_content.py.
ALTER TABLE agreements
    ADD COLUMN IF NOT EXISTS loan_laptop BOOLEAN NOT NULL DEFAULT FALSE AFTER valid_until;

-- Ohjeen pysyvä tunniste = Markdown-tiedoston nimi ilman .md-päätettä,
-- esim. "after-hours-support". Ohjeiden väliset linkit viittaavat siihen.
ALTER TABLE guides
    ADD COLUMN IF NOT EXISTS slug VARCHAR(100) NULL UNIQUE AFTER guide_id;
