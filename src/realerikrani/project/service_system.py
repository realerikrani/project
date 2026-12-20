import json
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Final

import jwt
from cryptography.exceptions import UnsupportedAlgorithm
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from .error import (
    ProjectTokenError,
    PublicKeyInvalidError,
)

_ALGORITHM: Final[str] = "RS256"
_MAX_KEYRING_SIZE: Final[int] = 16
_MAX_KEY_SIZE: Final[int] = 12_000
_MAX_KEYRING_SIZE_BYTES: Final[int] = _MAX_KEYRING_SIZE * _MAX_KEY_SIZE
_MAX_KEY_PATH_SIZE: Final[int] = 4096
_MIN_RSA_BITS: Final[int] = 2048
_MAX_RSA_BITS: Final[int] = 8192
_KEY_ID_PATTERN: Final[re.Pattern[str]] = re.compile(r"[A-Za-z0-9._-]{1,64}")


def _unique_json_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key ID")
        result[key] = value
    return result


def load_keyring(
    raw_keyring: str, *, base_directory: Path
) -> dict[str, rsa.RSAPublicKey]:
    try:
        keyring_size = len(raw_keyring.encode("utf-8"))
    except UnicodeEncodeError:
        raise PublicKeyInvalidError from None
    if keyring_size > _MAX_KEYRING_SIZE_BYTES:
        raise PublicKeyInvalidError

    try:
        parsed = json.loads(raw_keyring, object_pairs_hook=_unique_json_object)
    except ValueError:
        raise PublicKeyInvalidError from None

    if not isinstance(parsed, dict) or not 1 <= len(parsed) <= _MAX_KEYRING_SIZE:
        raise PublicKeyInvalidError

    keyring: dict[str, rsa.RSAPublicKey] = {}
    for key_id, key_path_value in parsed.items():
        if not isinstance(key_id, str):
            raise PublicKeyInvalidError
        if _KEY_ID_PATTERN.fullmatch(key_id) is None:
            raise PublicKeyInvalidError

        if (
            not isinstance(key_path_value, str)
            or not key_path_value
            or len(key_path_value) > _MAX_KEY_PATH_SIZE
        ):
            raise PublicKeyInvalidError

        try:
            configured_path = Path(key_path_value)
            if configured_path.is_absolute():
                public_key_path = configured_path
            else:
                base_path = base_directory.resolve()
                public_key_path = (base_path / configured_path).resolve()
                public_key_path.relative_to(base_path)
            pem_bytes = public_key_path.read_bytes()
        except (OSError, RuntimeError, ValueError):
            raise PublicKeyInvalidError from None

        if not pem_bytes or len(pem_bytes) > _MAX_KEY_SIZE:
            raise PublicKeyInvalidError

        try:
            public_key = serialization.load_pem_public_key(pem_bytes)
        except (TypeError, ValueError, UnsupportedAlgorithm):
            raise PublicKeyInvalidError from None

        if (
            not isinstance(public_key, rsa.RSAPublicKey)
            or not _MIN_RSA_BITS <= public_key.key_size <= _MAX_RSA_BITS
        ):
            raise PublicKeyInvalidError
        keyring[key_id] = public_key

    return keyring


def verify_jwt(token: str, keyring: Mapping[str, rsa.RSAPublicKey]) -> None:
    try:
        key_id = jwt.get_unverified_header(token).get("kid")
    except jwt.InvalidTokenError:
        raise ProjectTokenError from None

    if not isinstance(key_id, str) or key_id not in keyring:
        raise ProjectTokenError

    key = keyring[key_id]

    if not isinstance(key, rsa.RSAPublicKey):
        raise PublicKeyInvalidError

    try:
        jwt.decode(token, key=key, algorithms=[_ALGORITHM], issuer="system")
    except jwt.InvalidTokenError:
        raise ProjectTokenError from None
