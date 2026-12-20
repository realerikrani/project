import json
from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPublicKey
from flask import Flask

import realerikrani.project.app as project_app

if TYPE_CHECKING:
    from flask import Blueprint

_DEMO_KEYS = Path(__file__).resolve().parents[1] / "demo_keys"


def test_new_app_instance_loads_updated_keyring(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    key_id1 = "demo-system"
    key_id2 = "demo-system-next"
    public_key1 = _DEMO_KEYS / "public_key6.pem"
    public_key2 = _DEMO_KEYS / "public_key2.pem"
    keyring_path = tmp_path / "system-keyring"
    keyring_path.write_text(json.dumps({key_id1: str(public_key1)}), encoding="utf-8")
    monkeypatch.setenv("CREDENTIALS_DIRECTORY", str(tmp_path))

    loaded_keyrings: list[dict[str, RSAPublicKey]] = []
    make_system_blueprint = project_app.make_system_blueprint

    def capture_keyring(keyring: dict[str, RSAPublicKey]) -> "Blueprint":
        loaded_keyrings.append(keyring)
        return make_system_blueprint(keyring)

    monkeypatch.setattr(project_app, "make_system_blueprint", capture_keyring)
    project_app.register_project_with_trusted_system_endpoints(Flask("first"))

    keyring_path.write_text(json.dumps({key_id2: str(public_key2)}), encoding="utf-8")
    project_app.register_project_with_trusted_system_endpoints(Flask("second"))

    assert set(loaded_keyrings[0]) == {key_id1}
    assert set(loaded_keyrings[1]) == {key_id2}
