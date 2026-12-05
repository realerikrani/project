from pathlib import Path
from time import time

import jwt
import pytest

from realerikrani.project.error import (
    ProjectTokenError,
    PublicKeyInvalidError,
)
from realerikrani.project.service_system import verify_jwt

_DEMO_KEYS = Path(__file__).resolve().parents[1] / "demo_keys"
_PRIVATE_KEY = (_DEMO_KEYS / "private_key.pem").read_text()
_PUBLIC_KEY = (_DEMO_KEYS / "public_key.pem").read_text()


def test_it_rejects_invalid_public_key():
    invalid_public_key = "not a PEM public key"

    with pytest.raises(PublicKeyInvalidError):
        verify_jwt("header.payload.signature", invalid_public_key)


def test_it_rejects_invalid_jwt():
    with pytest.raises(ProjectTokenError):
        verify_jwt("header.payload.signature", _PUBLIC_KEY)


def test_it_accepts_valid_jwt():
    token = jwt.encode(
        {
            "iss": "system",
            "exp": int(time()) + 60,
        },
        _PRIVATE_KEY,
        algorithm="RS256",
    )

    verify_jwt(token, _PUBLIC_KEY)
