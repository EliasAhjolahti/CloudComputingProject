"""HTTP client for the Company Brain API.

The desktop app never talks to the database. All data comes from the Flask
API through Nginx: app -> Nginx (proxy) -> Flask (api) -> MariaDB (db).
"""

import requests


class ApiError(Exception):
    """Raised when the API cannot be reached or returns an error.

    The message is in Finnish because it is shown to the user as is.
    """


class ApiClient:
    def __init__(self, base_url, timeout=5):
        # Strip a trailing slash so "http://host/" + "/api/..." gives no "//".
        self.base_url = base_url.rstrip("/")
        # Seconds to wait for the API before giving up.
        self.timeout = timeout
        # A Session reuses the TCP connection between requests.
        self.session = requests.Session()

    def _get(self, path, params=None):
        """Send a GET request and return the decoded JSON body.

        All network and HTTP problems are turned into ApiError, so the UI
        only has to handle one exception type.
        """
        url = f"{self.base_url}{path}"
        try:
            response = self.session.get(url, params=params, timeout=self.timeout)
            # Turn 4xx/5xx status codes into requests.HTTPError.
            response.raise_for_status()
            return response.json()
        except requests.Timeout:
            # The server accepted the connection but did not answer in time.
            raise ApiError(f"API ei vastannut ajoissa ({url})") from None
        except requests.ConnectionError:
            # Wrong address, server down, or no network.
            raise ApiError(f"API-yhteys epäonnistui ({self.base_url})") from None
        except requests.HTTPError as e:
            # The API answered with an error, e.g. 404 or 500.
            raise ApiError(f"API palautti virheen {e.response.status_code}") from None
        except ValueError:
            # The body was not valid JSON (e.g. an HTML error page).
            raise ApiError("API palautti virheellistä dataa") from None

    def health(self):
        """GET /api/health. Returns {"status": "ok"} when the API is up."""
        return self._get("/api/health")

    def search_customers(self, q=""):
        """GET /api/customers?q=. Search by name or ID; empty q returns all.

        Returns a list of dicts with the keys customer_id,
        organisation_name, support_email and site.
        """
        return self._get("/api/customers", params={"q": q})
