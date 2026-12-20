from pathlib import Path

import pytest


@pytest.fixture
def system_keyring_directory() -> Path:
    return Path(__file__).parent / "demo_keys"
