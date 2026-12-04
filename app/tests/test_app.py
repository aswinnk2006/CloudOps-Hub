import pytest

from app.app import app
from app.database import db


@pytest.fixture
def client():

    app.config["TESTING"] = True
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite://"

    with app.app_context():
        db.create_all()

        with app.test_client() as client:
            yield client

        db.session.remove()
        db.drop_all()


def test_home(client):

    response = client.get("/")

    assert response.status_code == 200
    assert b"CloudOps Hub" in response.data


def test_health(client):

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json["status"] == "healthy"


def test_readiness(client):

    response = client.get("/ready")

    assert response.status_code == 200
    assert response.json["database"] == "connected"


def test_deployments(client):

    response = client.get("/api/deployments")

    assert response.status_code == 200