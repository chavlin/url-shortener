"""
Endpoints for the application are defined here.

This structure is fine for simple demo; but as app grows in complexity
might prefer using Flask Blueprint for route structure which can
link directly to View functions imported elsewhere.
"""

import json
import logging

import flask
from flask import Response, redirect, request
from pydantic import BaseModel, ValidationError
from sqlalchemy.exc import IntegrityError
from werkzeug.wrappers import Response as WerkzeugResponse

from src.database import SessionLocal
from src.models import URL
from src.schemas import ShortURLRequest, ShortURLResponse


def send_successful_response(response_body: BaseModel) -> Response:
    return Response(response_body.model_dump_json(), status=200, mimetype="application/json")


def send_error_response(message: str, status: int) -> Response:
    return Response(json.dumps({"error": message}), status=status, mimetype="application/json")


# This is the actual app code
def create_app() -> flask.Flask:
    app = flask.Flask("url-shortener")
    app.logger.setLevel(logging.INFO)

    @app.route("/health-check", methods=["GET"])
    def health_check() -> Response:
        app.logger.info("Health Check!")
        return Response("All Good!", status=200)

    @app.route("/v1/short_url/create", methods=["POST"])
    def post_short_url() -> Response:
        app.logger.info("Creating short url ...")

        try:
            body = ShortURLRequest.model_validate(request.get_json() or {})
        except ValidationError as e:
            return send_error_response(e.errors()[0]["msg"], 400)

        with SessionLocal() as session:
            try:
                url = URL(long_url=str(body.url))
                session.add(url)
                session.flush()  # populates url.id without committing
                short_code = URL.encode(url.id)
                url.short_code = short_code
                session.commit()
            except IntegrityError:
                session.rollback()
                url = session.query(URL).filter_by(long_url=str(body.url)).one()
            if url.short_code is None:
                return send_error_response(
                    f"URL record {url.id} has no short_code — data integrity error", 500
                )
            return send_successful_response(
                ShortURLResponse(
                    short_code=url.short_code,
                    long_url=url.long_url,
                )
            )

    @app.route("/v1/short_url", methods=["GET"])
    def get_short_url() -> Response:
        app.logger.info("Getting short_url translation...")

        code = request.args.get("code")
        if not code:
            return send_error_response("Missing 'code' query parameter", 400)

        try:
            url_id = URL.decode(code)
        except ValueError:
            return send_error_response(f"Invalid short code '{code}'", 404)

        with SessionLocal() as session:
            url = session.get(URL, url_id)
            if not url:
                return send_error_response(f"No URL found for code '{code}'", 404)
            if url.short_code is None:
                return send_error_response(
                    f"URL record {url.id} has no short_code — data integrity error", 500
                )
            return send_successful_response(
                ShortURLResponse(
                    short_code=url.short_code,
                    long_url=url.long_url,
                )
            )

    @app.route("/v1/short_url", methods=["DELETE"])
    def delete_short_url() -> Response:
        app.logger.info("Deleting short_url...")

        code = request.args.get("code")
        if not code:
            return send_error_response("Missing 'code' query parameter", 400)

        try:
            url_id = URL.decode(code)
        except ValueError:
            return send_error_response(f"Invalid short code '{code}'", 404)

        with SessionLocal() as session:
            url = session.get(URL, url_id)
            if not url:
                return send_error_response(f"No URL found for code '{code}'", 404)
            session.delete(url)
            session.commit()
            return Response("", status=204)

    # For production: this would likely be redesigned
    # as a more succinct url similar to bit.ly/<shortcode>
    @app.route("/v1/short_url/redirect", methods=["GET"])
    def get_short_url_redirect() -> WerkzeugResponse:
        app.logger.info("Redirecting to short_url...")

        code = request.args.get("code")
        if not code:
            return send_error_response("Missing 'code' query parameter", 400)

        try:
            url_id = URL.decode(code)
        except ValueError:
            return send_error_response(f"Invalid short code '{code}'", 404)

        with SessionLocal() as session:
            url = session.get(URL, url_id)
            if not url:
                return send_error_response(f"No URL found for code '{code}'", 404)
            return redirect(url.long_url, code=302)

    return app
