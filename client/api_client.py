"""HTTP client for the Company Brain API (via Nginx)."""

import requests


class ApiError(Exception):
    """Raised when the API cannot be reached or returns an error."""


class ApiClient:
    def __init__(self, base_url, timeout=5):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()

    def _get(self, path, params=None):
        url = f"{self.base_url}{path}"
        try:
            response = self.session.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            return response.json()
        except requests.Timeout:
            raise ApiError(f"API ei vastannut ajoissa ({url})") from None
        except requests.ConnectionError:
            raise ApiError(f"API-yhteys epäonnistui ({self.base_url})") from None
        except requests.HTTPError as e:
            raise ApiError(f"API palautti virheen {e.response.status_code}") from None
        except ValueError:
            raise ApiError("API palautti virheellistä dataa") from None

    def health(self):
        return self._get("/api/health")

    def search_customers(self, q=""):
        return self._get("/api/customers", params={"q": q})
