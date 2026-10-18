import pytest
from app import create_app
from app.extensions import db
from app.models import Admin
@pytest.fixture()
def app(tmp_path):
    app=create_app({"TESTING":True,"WTF_CSRF_ENABLED":False,"SQLALCHEMY_DATABASE_URI":"sqlite:///"+str(tmp_path/"test.db"),"SECRET_KEY":"test"})
    with app.app_context():
        db.create_all(); user=Admin(email="admin@example.com",name="Admin"); user.set_password("secret"); db.session.add(user); db.session.commit()
    yield app
    with app.app_context(): db.drop_all()
@pytest.fixture()
def client(app): return app.test_client()
