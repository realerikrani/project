import os
from pathlib import Path
from uuid import uuid4

import pytest
from flask import Flask
from flask.testing import FlaskClient
from pytest_mock import MockerFixture

from realerikrani.project import bearer_extractor, service_system
from realerikrani.project.app import register_project_with_trusted_system_endpoints
from realerikrani.project.blueprint_system import repo


@pytest.fixture
def client():
    os.environ["CREDENTIALS_DIRECTORY"] = str(
        Path(__file__).resolve().parents[2] / "test" / "demo_keys"
    )
    app = register_project_with_trusted_system_endpoints(Flask(__name__))
    app.testing = True
    return app.test_client()


@pytest.fixture
def system_auth(mocker: MockerFixture):
    mocker.patch.object(
        bearer_extractor,
        "get_bearer",
        return_value="system-token",
    )
    mocker.patch.object(service_system, "verify_jwt")


@pytest.mark.usefixtures("system_auth")
def test_it_adds_project_to_group(
    client: FlaskClient,
    mocker: MockerFixture,
):
    add_project_to_group = mocker.patch.object(repo, "add_project_to_group")
    project_id = uuid4()
    group_id = uuid4()

    res = client.post(f"/system/projects/{project_id}/groups/{group_id}")

    assert res.status_code == 200
    assert res.json == {}
    add_project_to_group.assert_called_once_with(group_id, project_id)


@pytest.mark.usefixtures("system_auth")
def test_it_deletes_project_from_group(
    client: FlaskClient,
    mocker: MockerFixture,
):
    delete_project_from_group = mocker.patch.object(
        repo,
        "delete_project_from_group",
    )
    project_id = uuid4()
    group_id = uuid4()

    res = client.delete(f"/system/projects/{project_id}/groups/{group_id}")

    assert res.status_code == 200
    assert res.json == {}
    delete_project_from_group.assert_called_once_with(group_id, project_id)
