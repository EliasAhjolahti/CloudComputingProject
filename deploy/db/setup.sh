#!/usr/bin/env bash
# Company Brain: db-kontin asennus (MariaDB).
#
# Ajo db-kontissa rootina:  bash setup.sh /root/schema.sql
#
# 1. Avaa MariaDB:n sisäverkkoon (bind-address = 0.0.0.0).
# 2. Luo tietokannan company_brain ja sen taulut ja esimerkkidatan schema.sql:stä,
#    VAIN jos kantaa ei vielä ole. Olemassa olevaan kantaan ei kosketa.
# 3. Luo API:n käyttäjän company_api, joka saa yhdistää vain api-kontista.
#
# Voi ajaa uudelleen: jo tehdyt vaiheet ohitetaan, eikä dataa poisteta.
set -euo pipefail

DB_NAME="company_brain"
API_USER="company_api"
API_HOST="10.0.3.117"   # api-kontin sisäinen IP: vain sieltä saa yhdistää
SERVER_CNF="/etc/mysql/mariadb.conf.d/50-server.cnf"
SCHEMA_FILE="${1:-}"

if [[ $EUID -ne 0 ]]; then
    echo "Aja rootina." >&2
    exit 1
fi

# --- Salasanat --------------------------------------------------------------
# Luetaan näppäimistöltä, jotta ne eivät jää komentohistoriaan.
read -rsp "MariaDB:n root-salasana: " ROOT_PASSWORD; echo

# Root-salasana annetaan mysql-komennoille väliaikaisesta tiedostosta, jonka
# vain root voi lukea. Tiedosto poistetaan aina lopuksi.
MYSQL_CNF="$(mktemp)"
chmod 600 "$MYSQL_CNF"
trap 'rm -f "$MYSQL_CNF"' EXIT
printf '[client]\nuser=root\npassword=%s\n' "$ROOT_PASSWORD" > "$MYSQL_CNF"

sql() {
    mysql --defaults-extra-file="$MYSQL_CNF" "$@"
}

if ! sql -e "SELECT 1" > /dev/null; then
    echo "Kirjautuminen MariaDB:hen epäonnistui. Tarkista root-salasana." >&2
    exit 1
fi

# --- 1. Verkkoyhteydet ------------------------------------------------------
if grep -q "^bind-address *= *0.0.0.0" "$SERVER_CNF"; then
    echo "[1/3] bind-address on jo 0.0.0.0"
else
    sed -i 's/^bind-address.*/bind-address = 0.0.0.0/' "$SERVER_CNF"
    systemctl restart mariadb
    echo "[1/3] bind-address = 0.0.0.0, MariaDB käynnistetty uudelleen"
fi

# --- 2. Tietokanta ----------------------------------------------------------
if [[ -n "$(sql -N -e "SHOW DATABASES LIKE '$DB_NAME'")" ]]; then
    echo "[2/3] Tietokanta $DB_NAME on jo olemassa, schema.sql:ää ei ajeta"
else
    if [[ -z "$SCHEMA_FILE" || ! -f "$SCHEMA_FILE" ]]; then
        echo "Tietokantaa ei ole. Anna schema.sql: bash setup.sh /root/schema.sql" >&2
        exit 1
    fi
    sql -e "CREATE DATABASE $DB_NAME CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
    # schema.sql ei itse luo eikä valitse kantaa, joten kanta annetaan tässä.
    sql "$DB_NAME" < "$SCHEMA_FILE"
    echo "[2/3] Tietokanta $DB_NAME luotu, taulut ja data tiedostosta $SCHEMA_FILE"
fi

# --- 3. API:n käyttäjä ------------------------------------------------------
if [[ -n "$(sql -N -e "SELECT 1 FROM mysql.user WHERE User='$API_USER' AND Host='$API_HOST'")" ]]; then
    echo "[3/3] Käyttäjä $API_USER@$API_HOST on jo olemassa"
else
    read -rsp "Uusi salasana käyttäjälle $API_USER: " API_PASSWORD; echo
    # Heittomerkki kahdennetaan, jotta se ei katkaise SQL-merkkijonoa.
    API_PASSWORD_SQL="${API_PASSWORD//\'/\'\'}"
    sql -e "CREATE USER '$API_USER'@'$API_HOST' IDENTIFIED BY '$API_PASSWORD_SQL'"
    echo "[3/3] Käyttäjä $API_USER@$API_HOST luotu"
fi
# Oikeudet annetaan joka kerta, jotta ne ovat varmasti oikeat.
sql -e "GRANT SELECT, INSERT, UPDATE, DELETE ON $DB_NAME.* TO '$API_USER'@'$API_HOST'"

echo
echo "Valmis. Tietokannan taulut:"
sql -e "SHOW TABLES FROM $DB_NAME"
