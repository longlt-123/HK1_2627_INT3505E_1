import pytest

from app import create_app
from models import db


@pytest.fixture
def app():
    app = create_app({
        "TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://",
        "API_KEYS": {"sk_test_c1": "c1", "sk_test_c2": "c2"}, "ADMIN_KEY": "sk_test_admin",
    })
    yield app
    with app.app_context():
        db.session.remove()
        db.engine.dispose()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def shop():
    return {"X-API-Key": "sk_test_c1"}


@pytest.fixture
def admin():
    return {"X-API-Key": "sk_test_admin"}


@pytest.fixture
def order():
    return {"order_id": "DH42", "sku": "TS-M", "reason": "wrong_size"}
