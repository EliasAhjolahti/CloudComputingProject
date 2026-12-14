"""HTTP client for the Company Brain API.

The desktop app never talks to the database. All data comes from the Flask
API through Nginx: app -> Nginx (proxy) -> Flask (api) -> MariaDB (db).
"""

from urllib.parse import quote

import requests


class ApiError(Exception):
    """Raised when the API cannot be reached or returns an error.

    The message is in Finnish because it is shown to the user as is.
    status is the HTTP status code (e.g. 404), or None for network errors.
    """

    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status


class ApiClient:
    def __init__(self, base_url, timeout=5):
        # Strip a trailing slash so "http://host/" + "/api/..." gives no "//".
        self.base_url = base_url.rstrip("/")
        # Seconds to wait for the API before giving up.
        self.timeout = timeout
        # A Session reuses the TCP connection between requests.
        self.session = requests.Session()

    def _get(self, path, params=None):
        """Send a GET request and return the response.

        All network and HTTP problems are turned into ApiError, so the UI
        only has to handle one exception type.
        """
        url = f"{self.base_url}{path}"
        try:
            response = self.session.get(url, params=params, timeout=self.timeout)
            # Turn 4xx/5xx status codes into requests.HTTPError.
            response.raise_for_status()
            return response
        except requests.Timeout:
            # The server accepted the connection but did not answer in time.
            raise ApiError(f"API ei vastannut ajoissa ({url})") from None
        except requests.ConnectionError:
            # Wrong address, server down, or no network.
            raise ApiError(f"API-yhteys epäonnistui ({self.base_url})") from None
        except requests.HTTPError as e:
            # The API answered with an error, e.g. 404 or 500. Our API sends
            # {"error": "..."} with a Finnish message; use it when present.
            status = e.response.status_code
            try:
                message = e.response.json()["error"]
            except (ValueError, KeyError, TypeError):
                message = f"API palautti virheen {status}"
            raise ApiError(message, status) from None
        except requests.RequestException:
            # Anything else, e.g. the connection broke in the middle.
            raise ApiError(f"API-kutsu epäonnistui ({url})") from None

    def _get_json(self, path, params=None):
        """Send a GET request and return the decoded JSON body."""
        response = self._get(path, params)
        try:
            return response.json()
        except ValueError:
            # The body was not valid JSON (e.g. an HTML error page).
            raise ApiError("API palautti virheellistä dataa") from None

    def health(self):
        """GET /api/health. Returns {"status": "ok"} when the API is up."""
        return self._get_json("/api/health")

    def search_customers(self, q=""):
        """GET /api/customers?q=. Search by name or ID; empty q returns all.

        Returns a list of dicts with the keys customer_id,
        organisation_name, support_email and site.
        """
        return self._get_json("/api/customers", params={"q": q})

    def get_customer(self, customer_id):
        """GET /api/customers/<id>. One customer with the lists laptops,
        agreements (each with an `active` flag) and tickets."""
        return self._get_json(f"/api/customers/{_path(customer_id)}")

    def get_laptop(self, device_id):
        """GET /api/laptops/<id>. One laptop with its owner (`owner`)."""
        return self._get_json(f"/api/laptops/{_path(device_id)}")

    def get_laptop_tickets(self, device_id):
        """GET /api/laptops/<id>/tickets. The laptop's tickets, newest first."""
        return self._get_json(f"/api/laptops/{_path(device_id)}/tickets")

    def get_agreement_pdf(self, agreement_id):
        """GET /api/agreements/<id>/pdf. The PDF file's content as bytes."""
        content = self._get(f"/api/agreements/{_path(agreement_id)}/pdf").content
        if not content.startswith(b"%PDF"):
            raise ApiError("API ei palauttanut PDF-tiedostoa")
        return content

    def search_guides(self, q=""):
        """GET /api/guides?q=. Search titles and content; empty q returns all.

        Returns a list of dicts with guide_id, title and updated_at.
        """
        return self._get_json("/api/guides", params={"q": q})

    def get_guide(self, guide):
        """GET /api/guides/<id or slug>. One guide with its Markdown text
        (content_md). Links between guides use the slug."""
        return self._get_json(f"/api/guides/{_path(str(guide))}")


def _path(value):
    """Escape an ID for use in a URL path, so e.g. "/" or "?" typed by the
    user cannot change which endpoint is called."""
    return quote(value.strip(), safe="")
