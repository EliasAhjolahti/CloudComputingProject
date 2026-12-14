#!/usr/bin/env bash
# Company Brain: proxy-kontin asennus (Nginx).
#
# Ajo proxy-kontissa rootina, company-brain.conf samassa kansiossa:
#     bash install.sh
#
# 1. Pysäyttää Apachen (LAMP-pohjasta), jotta Nginx saa portin 80.
# 2. Asentaa Nginxin.
# 3. Ottaa käyttöön company-brain.conf:n ja poistaa oletussivun.
# 4. Tarkistaa asetukset ja lataa ne, sitten testaa API:n Nginxin kautta.
#
# Voi ajaa uudelleen: näin myös päivitetty asetus otetaan käyttöön.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
CONF="company-brain.conf"

if [[ $EUID -ne 0 ]]; then
    echo "Aja rootina." >&2
    exit 1
fi
if [[ ! -f "$SCRIPT_DIR/$CONF" ]]; then
    echo "$CONF puuttuu kansiosta $SCRIPT_DIR. Kopioi se install.sh:n viereen." >&2
    exit 1
fi

# --- 1. Apache pois ---------------------------------------------------------
if systemctl list-unit-files apache2.service 2> /dev/null | grep -q "^apache2.service"; then
    systemctl disable --now apache2
    echo "[1/4] Apache pysäytetty ja poistettu käytöstä"
else
    echo "[1/4] Apachea ei ole asennettu"
fi

# --- 2. Nginx ---------------------------------------------------------------
echo "[2/4] Asennetaan Nginx"
apt-get update -q
apt-get install -y -q nginx curl

# --- 3. Asetus --------------------------------------------------------------
cp "$SCRIPT_DIR/$CONF" "/etc/nginx/sites-available/$CONF"
ln -sf "/etc/nginx/sites-available/$CONF" "/etc/nginx/sites-enabled/$CONF"
rm -f /etc/nginx/sites-enabled/default
echo "[3/4] Asetus $CONF otettu käyttöön"

# --- 4. Tarkistus ja käyttöönotto -------------------------------------------
# nginx -t pysäyttää skriptin, jos asetuksessa on virhe, ennen kuin
# toimiva Nginx ladataan virheellisellä asetuksella.
nginx -t
systemctl enable nginx
systemctl reload nginx
echo "[4/4] Nginx ladattu uudella asetuksella"

echo
if curl -fs http://localhost/api/health > /dev/null; then
    echo "Valmis. API vastaa Nginxin kautta: http://localhost/api/health"
else
    echo "Nginx toimii, mutta API ei vastaa. Onko api-kontti asennettu ja käynnissä?" >&2
    exit 1
fi
