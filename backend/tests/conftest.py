import os
os.environ['DATABASE_URL']='sqlite://'
os.environ['SECRET_KEY']='test-only-secret'
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient
from app.db import Base, get_db
from app.main import app

@pytest.fixture()
def client():
    engine=create_engine('sqlite://',connect_args={'check_same_thread':False},poolclass=StaticPool)
    TestingSession=sessionmaker(bind=engine,autoflush=False,autocommit=False,expire_on_commit=False)
    Base.metadata.create_all(engine)
    def override_db():
        db=TestingSession()
        try:yield db
        finally:db.close()
    app.dependency_overrides[get_db]=override_db
    with TestClient(app) as c: yield c
    app.dependency_overrides.clear(); Base.metadata.drop_all(engine); engine.dispose()

@pytest.fixture()
def auth_headers(client):
    r=client.post('/api/v1/auth/register',json={'email':'operator@example.com','full_name':'Test Operator','password':'strong-password-123','role':'operator'})
    assert r.status_code==201, r.text
    token=client.post('/api/v1/auth/login',json={'email':'operator@example.com','password':'strong-password-123'}).json()['access_token']
    return {'Authorization':f'Bearer {token}'}
