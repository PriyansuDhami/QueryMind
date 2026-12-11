from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from fastapi import FastAPI, Depends
from fastapi.testclient import TestClient
from starlette.responses import Response
from app.models import Base, User
from app.auth import hasher, verify, issue_session, current_user
from app.db import get_db


def test_password_and_sessions(tmp_path):
    engine = create_engine(f'sqlite:///{tmp_path}/auth.db', connect_args={'check_same_thread': False})
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        user = User(name='Asha', email='asha@example.test', password_hash=hasher.hash('correct horse battery'))
        db.add(user)
        db.commit()
        assert verify('correct horse battery', user.password_hash)
        assert not verify('wrong', user.password_hash)
        app = FastAPI()
        app.dependency_overrides[get_db] = lambda: db
        @app.get('/me')
        def me(u=Depends(current_user)):
            return u.email
        client = TestClient(app)
        assert client.get('/me').status_code == 401
        response = Response()
        issue_session(db, user, response)
        client.headers['cookie'] = response.headers['set-cookie'].split(';')[0]
        assert client.get('/me').json() == user.email
