import os
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING

from flask import Flask
from flask.json.provider import DefaultJSONProvider
from realerikrani.flaskapierr import handle_error
from werkzeug.routing import UUIDConverter

from realerikrani.project import service_system
from realerikrani.project.blueprint import key_blueprint, project_blueprint
from realerikrani.project.blueprint_system import make_system_blueprint
from realerikrani.project.error import PublicKeyInvalidError

if TYPE_CHECKING:
    from cryptography.hazmat.primitives.asymmetric.rsa import RSAPublicKey


def _load_system_keyring() -> dict[str, "RSAPublicKey"]:
    credentials_dir = os.environ.get("CREDENTIALS_DIRECTORY")
    if not credentials_dir:
        raise RuntimeError("CREDENTIALS_DIRECTORY is not set or is empty")

    system_keyring_path = Path(credentials_dir) / "system-keyring"

    try:
        system_keyring = system_keyring_path.read_text(encoding="utf-8")
    except OSError as exc:
        msg = f"Cannot read trusted system keyring: {system_keyring_path}"
        raise RuntimeError(msg) from exc

    try:
        return service_system.load_keyring(
            system_keyring, base_directory=system_keyring_path.parent
        )
    except PublicKeyInvalidError as exc:
        msg = f"Trusted system keyring is invalid: {system_keyring_path}"
        raise RuntimeError(msg) from exc


def _register_common(app: Flask) -> None:
    app.url_map.converters["uuid"] = UUIDConverter
    app.register_blueprint(project_blueprint, url_prefix="/projects")
    app.register_blueprint(key_blueprint, url_prefix="/keys")
    app.register_error_handler(Exception, handle_error)
    app.json = DefaultJSONProvider(app)
    app.json.default = lambda obj: (
        obj.isoformat()
        if isinstance(obj, datetime)
        else DefaultJSONProvider.default(obj)
    )


def register_project(app: Flask) -> Flask:
    _register_common(app)
    return app


def register_project_with_trusted_system_endpoints(app: Flask) -> Flask:
    _register_common(app)

    system_keyring = _load_system_keyring()
    bp_system = make_system_blueprint(system_keyring)
    app.register_blueprint(bp_system, url_prefix="/system")

    return app
