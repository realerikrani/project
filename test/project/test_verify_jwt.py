import json
from pathlib import Path
from time import time

import jwt
import pytest

from realerikrani.project.error import (
    ProjectTokenError,
    PublicKeyInvalidError,
)
from realerikrani.project.service_system import load_keyring, verify_jwt

_DEMO_KEYS = Path(__file__).resolve().parents[1] / "demo_keys"
_PRIVATE_KEY = (_DEMO_KEYS / "private_key6.pem").read_text()
_PUBLIC_KEY = (_DEMO_KEYS / "public_key6.pem").read_text()
_PRIVATE_KEY2 = (_DEMO_KEYS / "private_key2.pem").read_text()
_PUBLIC_KEY2 = (_DEMO_KEYS / "public_key2.pem").read_text()
_KEY_ID = "demo-system"
_KEY_ID2 = "demo-system-next"
_KEYRING = load_keyring(
    json.dumps({_KEY_ID: "public_key6.pem", _KEY_ID2: "public_key2.pem"}),
    base_directory=_DEMO_KEYS,
)


def test_it_rejects_invalid_keyring_json():
    with pytest.raises(PublicKeyInvalidError):
        load_keyring("not a JSON keyring", base_directory=_DEMO_KEYS)


@pytest.mark.parametrize(
    "raw_keyring",
    [
        "{}",
        "[]",
        '{"invalid key id": "public_key.pem"}',
        '{"demo-system": "missing-public-key.pem"}',
        ('{"demo-system": "public_key.pem","demo-system": "public_key2.pem"}'),
        '{"demo-system": "../private_key.pem"}',
    ],
)
def test_it_rejects_invalid_keyrings(raw_keyring: str):
    with pytest.raises(PublicKeyInvalidError):
        load_keyring(raw_keyring, base_directory=_DEMO_KEYS)


def test_it_rejects_relative_key_path_outside_keyring_directory(
    tmp_path: Path,
) -> None:
    keyring_directory = tmp_path / "credentials"
    keyring_directory.mkdir()
    outside_key_path = tmp_path / "outside-public-key.pem"
    outside_key_path.write_text(_PUBLIC_KEY, encoding="utf-8")
    keyring = json.dumps({_KEY_ID: "../outside-public-key.pem"})

    with pytest.raises(PublicKeyInvalidError):
        load_keyring(keyring, base_directory=keyring_directory)


def test_it_rejects_invalid_jwt():
    with pytest.raises(ProjectTokenError):
        verify_jwt("header.payload.signature", _KEYRING)


def test_it_accepts_valid_jwt():
    token = jwt.encode(
        {
            "iss": "system",
            "exp": int(time()) + 60,
        },
        _PRIVATE_KEY,
        algorithm="RS256",
        headers={"kid": _KEY_ID},
    )

    verify_jwt(token, _KEYRING)


def test_it_rejects_jwt_without_key_id():
    token = jwt.encode(
        {"iss": "system", "exp": int(time()) + 60},
        _PRIVATE_KEY,
        algorithm="RS256",
    )

    with pytest.raises(ProjectTokenError):
        verify_jwt(token, _KEYRING)


def test_it_rejects_jwt_with_unknown_key_id():
    token = jwt.encode(
        {"iss": "system", "exp": int(time()) + 60},
        _PRIVATE_KEY,
        algorithm="RS256",
        headers={"kid": "unknown-system-key"},
    )

    with pytest.raises(ProjectTokenError):
        verify_jwt(token, _KEYRING)


def test_it_rejects_a_revoked_key():
    token = jwt.encode(
        {"iss": "system", "exp": int(time()) + 60},
        _PRIVATE_KEY,
        algorithm="RS256",
        headers={"kid": _KEY_ID},
    )

    with pytest.raises(ProjectTokenError):
        verify_jwt(token, {_KEY_ID2: _KEYRING[_KEY_ID2]})


def test_it_selects_the_key_matching_the_key_id():
    token = jwt.encode(
        {"iss": "system", "exp": int(time()) + 60},
        _PRIVATE_KEY2,
        algorithm="RS256",
        headers={"kid": _KEY_ID2},
    )

    verify_jwt(token, _KEYRING)


def test_it_rejects_signature_from_a_different_key():
    token = jwt.encode(
        {"iss": "system", "exp": int(time()) + 60},
        _PRIVATE_KEY2,
        algorithm="RS256",
        headers={"kid": _KEY_ID},
    )

    with pytest.raises(ProjectTokenError):
        verify_jwt(token, _KEYRING)
