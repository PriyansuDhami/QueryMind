import hashlib
import secrets
from datetime import timedelta
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import Depends, HTTPException, Request, Response
from sqlalchemy.orm import Session as DBSession
from .config import settings
from .db import get_db
from .models import User, Session, now

hasher = PasswordHasher()


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def issue_session(db, user, response: Response):
    token = secrets.token_urlsafe(48)
    db.add(Session(token_hash=digest(token), user_id=user.id, expires_at=now() + timedelta(hours=settings.session_hours)))
    db.commit()
    response.set_cookie('qm_session', token, httponly=True, secure=settings.cookie_secure, samesite='strict', max_age=settings.session_hours * 3600, path='/')


def current_user(request: Request, db: DBSession = Depends(get_db)):
    token = request.cookies.get('qm_session', '')
    session = db.get(Session, digest(token))
    if not session or session.expires_at < now():
        raise HTTPException(401, 'Please sign in.')
    user = db.get(User, session.user_id)
    if not user:
        raise HTTPException(401, 'Session is invalid.')
    return user


def verify(password, hashed):
    try:
        return hasher.verify(hashed, password)
    except VerificationError:
        return False
