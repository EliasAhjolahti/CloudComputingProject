#!/usr/bin/env bash
# Company Brain: api-kontin asennus ja päivitys (Flask + gunicorn + systemd).
#
# Ajo api-kontissa rootina:  bash install.sh
#
# 1. Asentaa järjestelmäpaketit (git, python3-venv, curl).
# 2. Kloonaa repon /opt/company-brain:iin tai päivittää sen main-haaraan.
# 3. Luo Python-ympäristön ja asentaa riippuvuudet.
# 4. Luo api/.env-tiedoston, jos sitä ei ole (kysyy company_api-salasanan).
# 5. Asentaa systemd-palvelun ja käynnistää API:n.
# 6. Tarkistaa, että API vastaa ja saa yhteyden tietokantaan.
#
# Voi ajaa uudelleen: näin myös uusi versio otetaan käyttöön.
set -euo pipefail

REPO_URL="https://github.com/EliasAhjolahti/CloudComputingProject.git"
APP_DIR="/opt/company-brain"
API_DIR="$APP_DIR/api"
SERVICE="company-brain-api"
API_URL="http://10.0.3.117:5000"

if [[ $EUID -ne 0 ]]; then
    echo "Aja rootina." >&2
    exit 1
fi

# --- 1. Paketit -------------------------------------------------------------
echo "[1/6] Asennetaan paketit"
apt-get update -q
apt-get install -y -q git python3-venv curl

# --- 2. Koodi ---------------------------------------------------------------
if [[ -d "$APP_DIR/.git" ]]; then
    echo "[2/6] Päivitetään koodi (main)"
    git -C "$APP_DIR" fetch --prune
    git -C "$APP_DIR" switch main
    git -C "$APP_DIR" pull --ff-only
else
    echo "[2/6] Kloonataan repo kansioon $APP_DIR"
    git clone "$REPO_URL" "$APP_DIR"
fi

# --- 3. Python-ympäristö ----------------------------------------------------
echo "[3/6] Asennetaan Python-riippuvuudet"
if [[ ! -x "$API_DIR/.venv/bin/python" ]]; then
    python3 -m venv "$API_DIR/.venv"
fi
"$API_DIR/.venv/bin/pip" install -q -r "$API_DIR/requirements.txt"

# --- 4. Asetukset (.env) ----------------------------------------------------
if [[ -f "$API_DIR/.env" ]]; then
    echo "[4/6] $API_DIR/.env on jo olemassa, sitä ei muuteta"
else
    read -rsp "company_api-käyttäjän salasana: " DB_PASSWORD; echo
    cp "$API_DIR/.env.example" "$API_DIR/.env"
    # Salasana lisätään tiedoston loppuun: .env.examplen tyhjä DB_PASSWORD=
    # poistetaan ensin, jottei sama avain ole kahdesti.
    sed -i '/^DB_PASSWORD=/d' "$API_DIR/.env"
    printf 'DB_PASSWORD=%s\n' "$DB_PASSWORD" >> "$API_DIR/.env"
    echo "[4/6] $API_DIR/.env luotu"
fi
# Vain root voi muokata tiedostoa ja vain palvelu (www-data) lukea sitä.
chown root:www-data "$API_DIR/.env"
chmod 640 "$API_DIR/.env"

# --- 5. Palvelu -------------------------------------------------------------
echo "[5/6] Asennetaan ja käynnistetään palvelu $SERVICE"
cp "$APP_DIR/deploy/api/$SERVICE.service" /etc/systemd/system/
systemctl daemon-reload
systemctl enable "$SERVICE"
systemctl restart "$SERVICE"

# --- 6. Tarkistus -----------------------------------------------------------
echo "[6/6] Tarkistetaan"
# Gunicorn tarvitsee hetken käynnistyäkseen.
for _ in 1 2 3 4 5; do
    if curl -fs "$API_URL/api/health" > /dev/null; then
        break
    fi
    sleep 1
done

if ! curl -fs "$API_URL/api/health" > /dev/null; then
    echo "API ei vastaa. Lokit: journalctl -u $SERVICE -n 50 --no-pager" >&2
    exit 1
fi
if ! curl -fs "$API_URL/api/customers" > /dev/null; then
    echo "API vastaa, mutta tietokantahaku epäonnistui. Tarkista $API_DIR/.env" >&2
    echo "ja db-kontin asennus. Lokit: journalctl -u $SERVICE -n 50 --no-pager" >&2
    exit 1
fi

echo
echo "Valmis. API vastaa osoitteessa $API_URL ja saa yhteyden tietokantaan."
