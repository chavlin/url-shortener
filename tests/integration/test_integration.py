"""
End-to-end regression tests against a live service (default: http://localhost:5001).

Each test makes real HTTP requests to the running Docker service.
"""

import uuid

import pytest
import requests

from src.models import URL

BASE_URL = "http://localhost:5001"


@pytest.fixture(scope="module")
def created_short_url():
    """Create one short URL for this module; shared by tests that need a valid code.
    Yields (short_code, long_url) and deletes the record on teardown.
    """
    long_url = f"https://example.com/regression-{uuid.uuid4()}"
    resp = requests.post(f"{BASE_URL}/v1/short_url/create", json={"url": long_url})
    assert resp.status_code == 200, f"Fixture setup failed: {resp.text}"
    data = resp.json()
    yield data["short_code"], data["long_url"]
    requests.delete(f"{BASE_URL}/v1/short_url", params={"code": data["short_code"]})


class TestHealthCheck:
    def test_health_check_success(self):
        resp = requests.get(f"{BASE_URL}/health-check")
        assert resp.status_code == 200
        assert resp.text == "All Good!"


class TestCreateShortURL:
    def test_create_short_url_success(self):
        long_url = f"https://example.com/create-{uuid.uuid4()}"
        resp = requests.post(f"{BASE_URL}/v1/short_url/create", json={"url": long_url})

        assert resp.status_code == 200
        data = resp.json()
        assert "short_code" in data
        assert data["long_url"] == long_url

    def test_create_short_url_validation_error(self):
        resp = requests.post(f"{BASE_URL}/v1/short_url/create", json={"url": "not-a-valid-url"})

        assert resp.status_code == 400
        assert "error" in resp.json()

    def test_create_short_url_url_too_long(self):
        long_url = "https://example.com/" + "a" * 490  # exceeds max_length=500
        resp = requests.post(f"{BASE_URL}/v1/short_url/create", json={"url": long_url})

        assert resp.status_code == 400
        assert "error" in resp.json()

    def test_create_short_url_missing_url_field(self):
        resp = requests.post(f"{BASE_URL}/v1/short_url/create", json={})

        assert resp.status_code == 400
        assert "error" in resp.json()

    def test_create_short_url_malformed_body(self):
        # Flask rejects non-parseable JSON before our handler runs — no JSON body guaranteed
        resp = requests.post(
            f"{BASE_URL}/v1/short_url/create",
            data="not json",
            headers={"Content-Type": "application/json"},
        )

        assert resp.status_code == 400

    def test_create_duplicate_url_returns_existing(self, created_short_url):
        code, long_url = created_short_url
        resp = requests.post(f"{BASE_URL}/v1/short_url/create", json={"url": long_url})

        assert resp.status_code == 200
        data = resp.json()
        assert data["short_code"] == code
        assert data["long_url"] == long_url


class TestGetShortURL:
    def test_get_short_url_success(self, created_short_url):
        code, long_url = created_short_url
        resp = requests.get(f"{BASE_URL}/v1/short_url", params={"code": code})

        assert resp.status_code == 200
        data = resp.json()
        assert data["short_code"] == code
        assert data["long_url"] == long_url

    def test_get_short_url_missing_code_param(self):
        resp = requests.get(f"{BASE_URL}/v1/short_url")

        assert resp.status_code == 400
        assert "error" in resp.json()

    def test_get_short_url_invalid_code(self):
        invalid_code = "----"  # characters outside the base62 alphabet
        resp = requests.get(f"{BASE_URL}/v1/short_url", params={"code": invalid_code})

        assert resp.status_code == 404
        assert "error" in resp.json()

    def test_get_short_url_nonexistent_code(self):
        # valid base62, decodes to an ID far too large to exist
        nonexistent_code = URL.ALPHABET[-1] * 8
        resp = requests.get(f"{BASE_URL}/v1/short_url", params={"code": nonexistent_code})

        assert resp.status_code == 404
        assert "error" in resp.json()


class TestRedirectURL:
    def test_redirect_success(self, created_short_url):
        code, long_url = created_short_url
        resp = requests.get(
            f"{BASE_URL}/v1/short_url/redirect",
            params={"code": code},
            allow_redirects=False,
        )

        assert resp.status_code == 302
        assert resp.headers["Location"] == long_url

    def test_redirect_missing_code_param(self):
        resp = requests.get(f"{BASE_URL}/v1/short_url/redirect")

        assert resp.status_code == 400
        assert "error" in resp.json()

    def test_redirect_invalid_code(self):
        invalid_code = "----"  # characters outside the base62 alphabet
        resp = requests.get(
            f"{BASE_URL}/v1/short_url/redirect",
            params={"code": invalid_code},
            allow_redirects=False,
        )

        assert resp.status_code == 404
        assert "error" in resp.json()

    def test_redirect_nonexistent_code(self):
        # valid base62, decodes to an ID far too large to exist
        nonexistent_code = URL.ALPHABET[-1] * 8
        resp = requests.get(
            f"{BASE_URL}/v1/short_url/redirect",
            params={"code": nonexistent_code},
            allow_redirects=False,
        )

        assert resp.status_code == 404
        assert "error" in resp.json()


class TestDeleteShortURL:
    def test_delete_short_url_success(self):
        long_url = f"https://example.com/delete-{uuid.uuid4()}"
        create_resp = requests.post(f"{BASE_URL}/v1/short_url/create", json={"url": long_url})
        assert create_resp.status_code == 200, f"Setup failed: {create_resp.text}"
        code = create_resp.json()["short_code"]

        resp = requests.delete(f"{BASE_URL}/v1/short_url", params={"code": code})
        assert resp.status_code == 204

        # Verify it's gone
        lookup = requests.get(f"{BASE_URL}/v1/short_url", params={"code": code})
        assert lookup.status_code == 404

    def test_delete_short_url_missing_code_param(self):
        resp = requests.delete(f"{BASE_URL}/v1/short_url")

        assert resp.status_code == 400
        assert "error" in resp.json()

    def test_delete_short_url_invalid_code(self):
        invalid_code = "----"  # characters outside the base62 alphabet
        resp = requests.delete(f"{BASE_URL}/v1/short_url", params={"code": invalid_code})

        assert resp.status_code == 404
        assert "error" in resp.json()

    def test_delete_short_url_nonexistent_code(self):
        # valid base62, decodes to an ID far too large to exist
        nonexistent_code = URL.ALPHABET[-1] * 8
        resp = requests.delete(f"{BASE_URL}/v1/short_url", params={"code": nonexistent_code})

        assert resp.status_code == 404
        assert "error" in resp.json()
