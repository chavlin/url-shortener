# URL Shortener

## Overview

A demo url shortener application, inspired by https://bit.ly

See [DesignDoc](./docs/DESIGN.md) to read more about the design philosophy.

## Pre-requisites
* To run the webserver:
    * [Docker](https://www.docker.com/)
* To develop on the service (update dependencies, run tests):
    * [Python 3.13](https://www.python.org/)
    * [uv](https://docs.astral.sh/uv/)

## Setup
Start the webserver:
`make docker-up`

Once the webserver is up, API requests can be made against `http://localhost:5001`.

Supported API requests are demoed via:
`uv run pytest tests/integration/test_integration.py -s -v`

API docs can be viewed by pasting the [OpenAPI](./docs/openapi.yaml) specs into a [SwaggerEditor](https://editor.swagger.io/).

## Tests
* Unit tests: `make test-unit`

* Integration tests (Require the webserver to be running): `make test-integration`

* All tests: `make test-all`
