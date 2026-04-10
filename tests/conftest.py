import json

import pytest
import requests


def _pretty_body(text: str) -> str:
    try:
        return json.dumps(json.loads(text), indent=2)
    except Exception:
        return text


@pytest.fixture(scope="session", autouse=True)
def log_http():
    """Print every HTTP request and response body to stdout.
    Visible when running: pytest -s
    """
    original_send = requests.Session.send

    def logged_send(self, prepared_request, **kwargs):
        print(f"\n>>> {prepared_request.method} {prepared_request.url}")
        if prepared_request.body:
            print(f"    Request body : {_pretty_body(prepared_request.body)}")

        response = original_send(self, prepared_request, **kwargs)

        print(f"<<< {response.status_code}")
        if response.text:
            print(f"    Response body: {_pretty_body(response.text)}")
        if "Location" in response.headers:
            print(f"    Location     : {response.headers['Location']}")

        return response

    requests.Session.send = logged_send
    yield
    requests.Session.send = original_send
